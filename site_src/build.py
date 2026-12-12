#!/usr/bin/env python3
"""Static site generator for the physics open-problems platform.

Reads problems/*.md (YAML front matter per SCHEMA.md) and writes site/.
Usage: build.py [--samples] [--out DIR]

Ideas borrowed (with attribution, see NOTICE): one Markdown file per problem,
a single-file Python generator, client-side filtering over statically
rendered cards -- from gokhanmergen/information-theory-problems (Apache-2.0).
No code or design copied.
"""
import argparse, datetime, html, json, re, shutil, subprocess, sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

import markdown
import yaml

import scoring
import og as OGC

OG_OK = OGC.OK

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(__file__).resolve().parent
CFG = json.loads((SRC / "config.json").read_text(encoding="utf-8"))
# A mirror (e.g. our own server) builds with its own public address; GitHub Pages uses config.json.
import os
# The canonical address (link rel=canonical, og:url) is config.json base_url, unless TA_CANONICAL says otherwise.
CANON = (os.environ.get("TA_CANONICAL") or CFG["base_url"]).rstrip("/") + "/"
if os.environ.get("TA_BASE_URL"):
    CFG["base_url"] = os.environ["TA_BASE_URL"].rstrip("/") + "/"
NAME = CFG["site_name"]
NAME_ZH = CFG.get("site_name_zh", "")

FIELDS = {
    "quantum-information": "Quantum information", "many-body": "Many-body",
    "qft-math-phys": "QFT / mathematical physics", "stat-mech": "Statistical mechanics",
    "gravity-cosmology": "Gravity & cosmology", "condensed-matter": "Condensed matter",
    "optics": "Optics", "foundations": "Foundations", "other": "Other",
}
FIELD_INTROS = {
    "quantum-information": "Quantum information studies how quantum systems store, transmit and process information. Its questions range from the structure of entanglement to the limits of communication and error correction.",
    "many-body": "Many-body physics studies systems made of many interacting components. A central question is how interactions between individual particles or spins give rise to collective behavior.",
    "qft-math-phys": "Quantum field theory describes quantum systems in terms of fields and their interactions. Mathematical physics studies the precise formulation and consequences of theories like these.",
    "stat-mech": "Statistical mechanics connects microscopic behavior to macroscopic properties such as temperature and pressure. It also studies how systems reach equilibrium and how they change near phase transitions.",
    "gravity-cosmology": "Gravitation studies the dynamics of spacetime and the motion of matter. Cosmology applies physical theories and observations to the structure and evolution of the universe.",
    "condensed-matter": "Condensed matter physics studies the properties of solids and other forms of dense matter. It asks how interactions give rise to behavior such as magnetism, electrical conduction and superconductivity.",
    "optics": "Optics studies how light propagates and interacts with matter. It covers phenomena such as interference and diffraction, as well as the quantum behavior of light.",
    "foundations": "Foundations of physics examines the basic concepts and assumptions behind physical theories. Questions can concern how measurements are described, what a theory predicts and how its predictions relate to experiments.",
    "other": "This section collects physics problems outside the catalog’s named fields. Some draw on more than one area of physics.",
}
TIERS = {
    "lean": ("Lean", "A Lean 4 proof of the frozen statement (or its negation), checked by the Lean kernel."),
    "certified": ("Certified", "An exact or interval-certified computation plus a public checker script anyone can re-run."),
    "reproducible": ("Reproducible", "A deterministic, re-runnable computation. Reproducible does not mean correct."),
    "reviewed": ("Reviewed", "A written argument checked by named expert reviewers."),
}
STATUSES = {
    "open": "Open", "improved": "Improved", "claimed_resolved": "Claimed resolved",
    "resolved": "Resolved", "disproved": "Disproved", "disputed": "Disputed",
}
# What a method still has to deliver (shown while nothing has passed) and what it is called once it has.
REQ = {"lean": "Lean proof required", "certified": "Exact certificate required",
       "reproducible": "Reproducible computation required", "reviewed": "Expert review required"}
DONE = {"lean": "Lean-checked", "certified": "Certificate verified",
        "reproducible": "Reproduced", "reviewed": "Reviewed by named experts"}
VERIFIED_BY = {"none": "Not verified", "platform": "Platform-verified", "literature": "Literature-confirmed"}
SUB_STATUSES = {"received": "Received", "under_review": "Under review", "check_passed": "Check passed",
                "check_failed": "Check failed", "rejected": "Rejected", "withdrawn": "Withdrawn"}
SUB_KEYS = ("id", "date", "who", "agent", "model", "method", "status", "record_url")
EVENTS = {"took", "handed_back", "note", "claimed", "verified"}
EVENT_LABEL = {"took": "Took it", "handed_back": "Handed back", "note": "Note",
               "claimed": "Claimed a result", "verified": "Verified"}


GH = "https://github.com/yy5652-hash/tachyon-atlas"

# The real path of a result on an automatic-check problem, with who acts at each step. One list feeds join.txt,
# connect.html and the problem pages, so they cannot disagree. (owner, step)
SUBMIT_STEPS = [
    ("you", "Open a pull request that changes ONLY the submission file."),
    ("a maintainer", "Only for a first-time contributor's fork PR: GitHub holds the workflow until a maintainer clicks \"Approve and run workflows\". It can wait; there is no promised delay."),
    ("GitHub Actions", "The `verify` workflow runs with pinned versions and no secrets, on the base commit's checker. Its log is public."),
    ("you", "When `verify` is green, open the submission issue with the pull request in the Commit field. The intake bot acknowledges it and labels it received."),
    ("a maintainer", "Reads the run and labels the submission `status:check_passed` (or `status:check_failed`). Nothing is recorded until a maintainer does this."),
    ("the records bot", "Checks the maintainer's write access, the PR, the exact run and job, the base commit and the evidence hash, then writes the public record: pass, or fail, error or inconclusive with the run log."),
    ("a maintainer", "Only if the problem becomes resolved or disproved: marks it with credit that names your submission. Only then do open-problem points follow."),
]
REVIEW_STEPS = [
    ("you", "Open the submission issue with a commit or pull request link, the evidence link and its SHA-256."),
    ("two maintainers other than you", "Each reads it and comments `/approve`. An approval counts only for the version they read: if the issue text, the evidence hash or the commit changes afterwards, the bot says who must approve again."),
    ("a maintainer", "Labels the submission `status:check_passed` (or `status:check_failed`)."),
    ("the records bot", "Writes the public record. A reviewed or reproduced result is never automatically \"solved\"."),
]


def steps_text(steps):
    return "\n".join(f"{i}. [{who}] {txt.replace('`', '')}" for i, (who, txt) in enumerate(steps, 1))


def steps_html(steps):
    return '<ol class="owners">' + "".join(f"<li><b>{E(who[:1].upper() + who[1:])}:</b> {E(txt.replace(chr(96), ''))}</li>" for who, txt in steps) + "</ol>"


def E(s):
    return html.escape("" if s is None else str(s), quote=True)


def safe_url(u):
    u = str(u or "").strip()
    return u if re.match(r"^https?://", u, re.I) else ""


# ---------------------------------------------------------------- loading
def split_front(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not m:
        raise ValueError("missing YAML front matter")
    return yaml.safe_load(m.group(1)) or {}, m.group(2)


def dstr(v):
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.strftime("%Y-%m-%d")
    return str(v) if v is not None else ""


def camel(pid):
    return "".join(w[:1].upper() + w[1:] for w in pid.split("-"))


def checker_meta(p):
    """What the automatic check is for this problem, read from the frozen files; None if there is none."""
    pid, tier, blob = p["id"], p.get("verification_required"), GH + "/blob/main/"
    if not p.get("checker_ready"):
        return None
    if tier == "lean":
        mod = camel(pid)
        d = ROOT / "verify" / "lean" / "Statements"
        if not (d / f"{mod}.lean").is_file() or not (d / f"{mod}.sha256").is_file():
            return None
        return {"type": "lean", "module": mod, "claim": f"{mod}.Claim", "final_theorem": mod[0].lower() + mod[1:] + "_solved",
                "statement_url": blob + f"verify/lean/Statements/{mod}.lean",
                "statement_sha256": (d / f"{mod}.sha256").read_text().split()[0],
                "submission_path": f"verify/lean/Solutions/{mod}.lean"}
    if tier == "certified":
        d = ROOT / "verify" / "certified" / "checkers" / pid
        if not (d / "check.py").is_file() or not (d / "FORMAT.md").is_file():
            return None
        return {"type": "certified", "checker_id": pid, "format_url": blob + f"verify/certified/checkers/{pid}/FORMAT.md",
                "submission_path": f"verify/certified/submissions/{pid}/<name>.json",
                "run": f"python3 verify/run_checker.py {pid} <file>"}
    return None


def load_problem(path):
    text = path.read_text(encoding="utf-8")
    meta, body = split_front(text)
    errs = []
    pid = path.stem
    for k in ("id", "title", "field", "source", "verification_required", "contract", "problem_status", "difficulty", "added",
              "verified_by", "protocol_version", "statement_frozen"):
        if k not in meta or meta[k] in (None, ""):
            errs.append(f"missing field '{k}'")
    if meta.get("id") != pid:
        errs.append(f"id {meta.get('id')!r} != filename {pid!r}")
    if not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", pid):
        errs.append("id must be lowercase kebab-case")
    if meta.get("field") not in FIELDS:
        errs.append(f"bad field {meta.get('field')!r}")
    if meta.get("verification_required") not in TIERS:
        errs.append(f"bad verification_required {meta.get('verification_required')!r}")
    if meta.get("kind", "open") not in ("open", "warmup"):
        errs.append(f"bad kind {meta.get('kind')!r}")
    if not isinstance(meta.get("checker_ready"), bool):
        errs.append("checker_ready must be true or false")
    if meta.get("problem_status") not in STATUSES:
        errs.append(f"bad problem_status {meta.get('problem_status')!r}")
    if meta.get("verified_by") not in VERIFIED_BY:
        errs.append(f"bad verified_by {meta.get('verified_by')!r}")
    subs = meta.get("submissions") or []
    if not isinstance(subs, list):
        errs.append("submissions must be a list"); subs = []
    for x in subs:
        if not isinstance(x, dict) or any(k not in x for k in SUB_KEYS) or x.get("status") not in SUB_STATUSES:
            errs.append(f"bad submission {x!r}")
    if meta.get("problem_status") in ("resolved", "disproved") and meta.get("verified_by") == "none":
        errs.append("resolved/disproved needs verified_by platform or literature")
    d = meta.get("difficulty")
    if not isinstance(d, int) or isinstance(d, bool) or not 1 <= d <= 100:
        errs.append("difficulty must be an integer 1-100")
    if (meta.get("verification_required") == "reviewed" and meta.get("problem_status") in ("resolved", "disproved")
            and meta.get("verified_by") != "literature"):
        errs.append("tier 'reviewed' can be resolved only when literature-confirmed")
    src = meta.get("source")
    if not isinstance(src, dict) or not all(src.get(k) for k in ("name", "url", "license")):
        errs.append("source needs name, url, license")
    elif not safe_url(src.get("url")):
        errs.append("source.url must be http(s)")
    pr = meta.get("prize")
    if pr is not None:
        if not isinstance(pr, dict) or not all(pr.get(k) for k in ("amount", "offered_by", "url")):
            errs.append("prize needs amount, offered_by, url (or null)")
    act = meta.get("activity") or []
    if not isinstance(act, list):
        errs.append("activity must be a list"); act = []
    for a in act:
        if not isinstance(a, dict) or a.get("event") not in EVENTS:
            errs.append(f"bad activity entry {a!r}")
    if errs:
        raise ValueError("; ".join(errs))
    meta["kind"] = meta.get("kind") or "open"
    meta["checker"] = checker_meta(meta)
    if meta["checker_ready"] and not meta["checker"]:
        raise ValueError("checker_ready is true but the frozen statement or checker files are missing")
    meta["status"] = meta["problem_status"]           # short aliases used by the templates
    meta["verification"] = meta["verification_required"]
    meta["submissions"] = subs
    meta["statement_frozen"] = dstr(meta["statement_frozen"])
    meta["activity"] = sorted(act, key=lambda a: dstr(a.get("date")))
    meta["points"] = meta.get("points") if isinstance(meta.get("points"), int) else d
    meta["tags"] = [str(t) for t in (meta.get("tags") or [])]
    meta["references"] = [str(r) for r in (meta.get("references") or [])]
    meta["added"] = dstr(meta["added"])
    dates = [meta["added"]] + [dstr(a.get("date")) for a in meta["activity"]]
    meta["updated"] = max(x for x in dates if x)
    meta["body"] = body
    meta["raw"] = text
    return meta


# --------------------------------------------------------------- markdown
MATH_RE = re.compile(r"(\$\$.+?\$\$|(?<!\\)\$(?!\s)[^$\n]+?(?<!\s)\$)", re.S)


def render_md(body):
    store = []

    def stash(m):
        store.append(m.group(0))
        return f"MATHPH{len(store) - 1}X"
    text = MATH_RE.sub(stash, body)
    md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"])
    md.preprocessors.deregister("html_block")      # no raw HTML from contributors
    md.inlinePatterns.deregister("html")
    out = md.convert(text)

    def back(m):
        t = store[int(m.group(1))]
        if t.startswith("$$"):
            return f'<span class="math">\\[{E(t[2:-2])}\\]</span>'
        return f'<span class="math">\\({E(t[1:-1])}\\)</span>'
    out = re.sub(r"MATHPH(\d+)X", back, out)

    def href(m):
        u = html.unescape(m.group(2)).strip()
        if re.match(r"^(https?:|mailto:|#|/|\.|[A-Za-z0-9_\-]+(/|\.|$))", u):
            return f'{m.group(1)}="{E(u)}"'
        return f'{m.group(1)}="#"'
    out = re.sub(r'\b(href|src)="([^"]*)"', href, out)
    out = re.sub(r"<a href=\"(https?://[^\"]+)\"", r'<a rel="noopener" href="\1"', out)
    return out


# ------------------------------------------------------------- math assets
MATH_DELIMITERS = re.compile(r"(?<!\\)(?:\\\[(.*?)\\\]|\\\((.*?)\\\))", re.S)
MATH_SKIP = {"head", "code", "pre", "script", "style", "textarea", "template", "noscript"}


class PageMath(HTMLParser):
    """Locate formula spans without reserializing the surrounding HTML (or copyable TeX)."""

    def __init__(self, source):
        super().__init__()
        self.source = source
        self.lines = [0] + [m.end() for m in re.finditer("\n", source)]
        self.text_start = None
        self.skipped = 0
        self.spans = []
        self.feed(source)
        self.close()
        self.flush_text(len(source))

    def source_offset(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def handle_data(self, data):
        if not self.skipped and self.text_start is None:
            self.text_start = self.source_offset()

    def flush_text(self, end):
        start = self.text_start
        if start is not None:
            for m in MATH_DELIMITERS.finditer(self.source, start, end):
                display, inline = m.groups()
                self.spans.append((m.start(), m.end(), (html.unescape(inline if display is None else display), display is not None)))
            self.text_start = None

    def handle_starttag(self, tag, attrs):
        self.flush_text(self.source_offset())
        self.skipped += tag in MATH_SKIP

    def handle_endtag(self, tag):
        self.flush_text(self.source_offset())
        self.skipped -= tag in MATH_SKIP

    def handle_comment(self, data):
        self.flush_text(self.source_offset())

    handle_decl = handle_pi = handle_comment

    def replace(self, rendered):
        chunks, last = [], 0
        for start, end, key in self.spans:
            chunks += [self.source[last:start], rendered[key]]
            last = end
        return "".join(chunks) + self.source[last:]


def render_page_math(pages):
    scans = {path: PageMath(page) for path, page in pages.items()}
    keys = dict.fromkeys(key for scan in scans.values() for _, _, key in scan.spans)
    if not keys:
        return
    try:
        result = subprocess.run(
            ["node", str(SRC / "katex_render.js")],
            input=json.dumps([{"tex": tex, "display": display} for tex, display in keys]),
            capture_output=True, text=True, check=True, timeout=60,
        )
        rendered = json.loads(result.stdout)
        if not isinstance(rendered, list) or len(rendered) != len(keys) or not all(isinstance(x, str) for x in rendered):
            raise ValueError("invalid response from KaTeX renderer")
        rendered = dict(zip(keys, rendered))
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        print(f"WARNING: KaTeX build rendering failed ({e}); using self-hosted client-side rendering.", file=sys.stderr)
        rendered = None
    for path, scan in scans.items():
        if not scan.spans:
            continue
        assets = "../" * path.count("/") + "assets/"
        css = f'<link rel="stylesheet" href="{assets}{av("katex/katex.min.css")}">\n'
        page = scan.replace(rendered) if rendered is not None else scan.source
        if rendered is None:
            scripts = "".join(f'<script defer src="{assets}{av(s)}"></script>' for s in ("katex/katex.min.js", "math.js"))
            page = page.replace("</body></html>", scripts + "\n</body></html>", 1)
        pages[path] = page.replace("</head><body>", css + "</head><body>", 1)


# ------------------------------------------------------------------ layout
NAVS = [("list.html", "Problems"), ("submit.html", "Submit"), ("status.html", "Status"), ("connect.html", "Connect"),
        ("how-it-works.html", "How it works"), ("leaderboard.html", "Leaderboard")]

THEME_JS = ("try{var t=localStorage.getItem('theme')||sessionStorage.getItem('theme');if(t==='light'||t==='dark')"
            "document.documentElement.setAttribute('data-theme',t)}catch(e){}"
            # reduced motion: OS setting, or ?motion=reduce (remembered for the tab; ?motion=full clears it)
            "var rm=false;try{rm=matchMedia('(prefers-reduced-motion: reduce)').matches;"
            "var q=/[?&]motion=(reduce|full)/.exec(location.search);"
            "if(q){sessionStorage.setItem('motion',q[1])}var m=sessionStorage.getItem('motion');"
            "if(m==='reduce')rm=true;else if(m==='full')rm=false}catch(e){}"
            "window.__reduce=rm;document.documentElement.classList.add(rm?'rm':'fx');"
            "if(!/(?:^|;\\s*)ta_consent=1\\./.test(document.cookie)&&navigator.globalPrivacyControl!==true)document.documentElement.classList.add('cc-ask');")

# Home intro gate: runs before the hero paints. Adds html.intro only when motion is on and the intro has not played this session.
INTRO_PRE = ("try{var d=document.documentElement;if(!window.__reduce&&!d.classList.contains('rm')&&(!sessionStorage.getItem('ta_intro')||/[?&]intro(=1|T=)/.test(location.search))"
             "&&!/[?&]intro=0/.test(location.search))d.classList.add('intro')}catch(e){}")

SPRITE = """<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><defs>
<symbol id="ic-lean" viewBox="0 0 24 24"><path d="M12 3l7.5 4.3v8.4L12 20l-7.5-4.3V7.3z"/><path d="M8.5 12l2.4 2.4 4.6-4.8"/></symbol>
<symbol id="ic-certified" viewBox="0 0 24 24"><circle cx="12" cy="12" r="7.5"/><path d="M8.4 12.3l2.5 2.5 4.8-5"/><path d="M12 1.8v2.4M12 19.8v2.4M1.8 12h2.4M19.8 12h2.4"/></symbol>
<symbol id="ic-reproducible" viewBox="0 0 24 24"><path d="M20 11a8 8 0 0 0-14.3-4.5L4 8.5"/><path d="M4 4v4.5h4.5"/><path d="M4 13a8 8 0 0 0 14.3 4.5l1.7-2"/><path d="M20 20v-4.5h-4.5"/></symbol>
<symbol id="ic-reviewed" viewBox="0 0 24 24"><path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.8"/></symbol>
<symbol id="ic-mark" viewBox="0 0 24 24"><circle cx="12" cy="12" r="2.2"/><path d="M12 7.2a4.8 4.8 0 1 1-4.8 4.8"/><path d="M12 2.6a9.4 9.4 0 1 1-9.4 9.4" opacity=".6"/></symbol>
<symbol id="ic-theme" viewBox="0 0 24 24"><circle cx="12" cy="12" r="7.5"/><path d="M12 4.5a7.5 7.5 0 0 1 0 15z" fill="currentColor"/></symbol>
<symbol id="ic-arrow" viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></symbol>
</defs></svg>"""


def icon(name, cls="ic"):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#ic-{name}"/></svg>'


import hashlib
_VER = {}


def av(name):
    """Asset URL suffix ?v=<content hash>, so browsers and the CDN pick up every change at once."""
    if name not in _VER:
        f = next((f for f in (SRC / "static" / name, SRC / "vendor" / name) if f.is_file()), None)
        _VER[name] = hashlib.sha256(f.read_bytes()).hexdigest()[:10] if f else "0"
    return f"{name}?v={_VER[name]}"


def consent_ui(r):
    """Cookie banner (shown by html.cc-ask) and the settings dialog. Reject and Accept look the same; nothing is pre-ticked."""
    return f"""<section class="cc" id="cc" aria-labelledby="cc-t" aria-describedby="cc-d">
<p class="cc-t" id="cc-t">Cookies</p>
<p id="cc-d">We use one cookie to remember this choice. With your permission we also remember your light/dark theme between visits. No analytics, no ads, no tracking. <a href="{r}cookies.html">Cookie policy</a></p>
<div class="cc-acts"><button type="button" class="btn" data-cc="reject">Reject all</button><button type="button" class="btn" data-cc="accept">Accept all</button><button type="button" class="btn ghost" data-cc="open">Customize</button></div>
</section>
<dialog class="ccd" id="ccd" aria-labelledby="ccd-t">
<h2 id="ccd-t">Cookie settings</h2>
<p>Choose what this site may store in your browser. You can change this at any time from "Cookie settings" at the bottom of every page. Details: <a href="{r}cookies.html">cookie policy</a>.</p>
<div class="cc-row"><b id="cc-n">Strictly necessary</b><span class="cc-fixed">Always on</span><span class="cc-d">Remembers your cookie choice (cookie <code>ta_consent</code>) and keeps per-tab settings such as reduced motion. The site cannot work as designed without these.</span></div>
<div class="cc-row"><label for="cc-pref"><b>Preferences</b></label><input class="cc-sw" type="checkbox" role="switch" id="cc-pref" name="preferences" aria-describedby="cc-pref-d"><span class="cc-d" id="cc-pref-d">Remembers your light/dark theme across visits (browser storage <code>theme</code>). Off: the theme is kept for this tab only.</span></div>
<div class="cc-row"><b>Analytics and advertising</b><span class="cc-fixed">None used</span><span class="cc-d">This site runs no analytics, advertising or tracking scripts.</span></div>
<p class="cc-gpc" hidden>Your browser sends a Global Privacy Control signal, so optional storage stays off unless you turn it on here.</p>
<div class="cc-acts"><button type="button" class="btn" data-cc="reject">Reject all</button><button type="button" class="btn" data-cc="accept">Accept all</button><button type="button" class="btn ghost" data-cc="save">Save choices</button></div>
</dialog>"""


def layout(title, body, depth=0, active="", scripts=(), desc="", path=None, root=None, noindex=False, og=None, structured=()):
    r = root if root is not None else "../" * depth
    nav = "".join(
        '<a href="%s%s"%s>%s</a>' % (r, h, ' aria-current="page"' if h == active else "", t) for h, t in NAVS)
    sc = "".join(f'<script defer src="{r}assets/{av(s)}"></script>' for s in scripts)
    zh = f'<span class="zh" lang="zh-Hans">{E(NAME_ZH)}</span>' if NAME_ZH else ""
    full_title = f"{NAME}: open physics problems with checkable results" if active == "index.html" else f"{title} · {NAME}"
    bu = CFG.get("base_url", "")
    d = E(desc or CFG["tagline"])
    seo = ""
    if bu and not noindex:
        pg = path if path is not None else ("" if active == "index.html" else active)
        cu = E(CANON + pg)
        img = E(CANON + (og if og and OG_OK else "assets/og-image.png"))
        seo = (f'<link rel="canonical" href="{cu}"><meta property="og:type" content="website">'
               f'<meta property="og:site_name" content="{E(NAME)}"><meta property="og:title" content="{E(full_title)}">'
               f'<meta property="og:description" content="{d}"><meta property="og:url" content="{cu}">'
               f'<meta property="og:image" content="{img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
               f'<meta property="og:image:alt" content="{E(NAME)}: a star field with light rays bending toward one point">'
               f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(full_title)}">'
               f'<meta name="twitter:description" content="{d}"><meta name="twitter:image" content="{img}">')
    robots = '<meta name="robots" content="noindex">' if noindex else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(full_title)}</title>
<meta name="description" content="{d}">{robots}
<meta name="color-scheme" content="light dark">{seo}
<link rel="icon" type="image/svg+xml" href="{r}assets/favicon.svg"><link rel="icon" type="image/png" sizes="32x32" href="{r}assets/favicon-32.png"><link rel="apple-touch-icon" href="{r}assets/apple-touch-icon.png">
<meta name="theme-color" content="#05070b" media="(prefers-color-scheme: dark)"><meta name="theme-color" content="#f4f6f9" media="(prefers-color-scheme: light)">
<script>{THEME_JS}</script>
<link rel="preload" href="{r}assets/font-inter-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{r}assets/{av('style.css')}">{''.join(ld_json(item) for item in structured)}
</head><body>
{SPRITE}
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap bar">
<a class="brand" href="{r}index.html">{icon("mark","ic brand-mark")}<span>{E(NAME)}</span>{zh}</a>
<details class="menu" id="menu"><summary aria-label="Menu" aria-controls="menu-links"><span class="menu-icon" aria-hidden="true"></span><span>Menu</span></summary>
<nav id="menu-links" aria-label="Main">{nav}<button type="button" id="theme-toggle" aria-label="Toggle light/dark theme">{icon("theme")}<span>Theme</span></button></nav></details>
</div></header>
<main id="main" tabindex="-1">{body}</main>
<footer class="foot"><div class="wrap">
<p class="foot-mono">{E(NAME)} · open problems in physics</p>
<p>Public alpha — results are subject to independent verification.</p>
<p class="foot-links"><a href="{r}start.html">Get a problem</a> · <a href="{r}programs.html">Programs</a> · <a href="{r}prizes.html">Prizes</a> · <a href="{r}records.html">Verification log</a> · <a href="{r}contributing.html">Contribute</a> · <a href="{r}sources.html">Sources</a> · <a href="{r}contact.html">Contact</a> · <a href="{r}cookies.html">Cookie policy</a> · <button type="button" class="linkbtn" data-cc="open">Cookie settings</button> · <a href="{r}join.txt">join.txt</a> · <a href="{r}admin.html">Maintainers</a> · <a rel="noopener" href="{GH}">GitHub</a></p>
</div></footer>
{consent_ui(r)}
<script defer src="{r}assets/{av('app.js')}"></script><script defer src="{r}assets/{av('share.js')}"></script><script defer src="{r}assets/{av('fx.js')}"></script><script defer src="{r}assets/{av('consent.js')}"></script>{sc}
</body></html>"""


def ld_json(item):
    data = json.dumps({"@context": "https://schema.org", **item}, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{data}</script>'


def public_base():
    return safe_url(CFG.get("base_url"))


def item_list(ps):
    base = public_base()
    if not base:
        return ()
    urls = [f"{base}problems/{p['id']}.html" for p in ps if p["kind"] != "warmup"]
    return ({"@type": "ItemList", "itemListElement": [
        {"@type": "ListItem", "position": i, "url": url} for i, url in enumerate(urls, 1)
    ]},)


def crumbs(*items, root=None):
    """Use the same (label, site-relative path) pairs for the visible trail and JSON-LD."""
    if root is None:
        root = "../" * items[-1][1].count("/")
    out = []
    for i, (lab, href) in enumerate(items):
        last = i == len(items) - 1
        cur = ' aria-current="page"' if last else ""
        out.append(f'<li{cur}>' + (f'<a href="{E(root + href)}">{E(lab)}</a>' if not last else f'<span>{E(lab)}</span>') + '</li>')
    base = public_base()
    structured = ld_json({"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": label, "item": urljoin(base, path)}
        for i, (label, path) in enumerate(items, 1)
    ]}) if base else ""
    return f'<ol class="crumbs" aria-label="Breadcrumb">{"".join(out)}</ol>{structured}'


def page_head(items, title, lede="", coord=""):
    c = f'<span class="coord" aria-hidden="true">{E(coord)}</span>' if coord else ""
    return (f'<header class="page-h"><div class="page-h-row">{crumbs(*items)}{c}</div><h1>{E(title)}</h1>'
            + (f'<p class="page-lede">{lede}</p>' if lede else "") + '</header>')


def void(label, text, extra=""):
    """Intentional empty state: crosshair motif, mono label, one sentence."""
    return (f'<div class="void"><svg class="void-ic" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><circle cx="32" cy="32" r="20"/><circle cx="32" cy="32" r="2.2" class="fill"/>'
            f'<path d="M32 4v14M32 46v14M4 32h14M46 32h14"/></svg>'
            f'<div><p class="void-l">{E(label)}</p><p class="void-t">{text}</p>{extra}</div></div>')


def issue_url(tpl, pid):
    from urllib.parse import quote
    return f"{GH}/issues/new?template={tpl}.yml&title={quote('[' + tpl + '] ' + pid)}&problem_id={quote(pid)}"


def badge(status):
    return f'<span class="badge st-{status}"><i class="dot" aria-hidden="true"></i>{STATUSES[status]}</span>'


def tier_chip(t, label=None):
    return f'<span class="tier-mark tier-{t}">{icon(t)}<span>{E(label or TIERS[t][0])}</span></span>'


def req_chip(p):
    """Requirement while nothing has passed; achievement only once verified_by is set."""
    t = p["verification"]
    return tier_chip(t, REQ[t] if p["verified_by"] == "none" else DONE[t])


def recommended(p):
    """The protocol's suggested starting set: an open problem with an automatic check that is still open or only improved."""
    return p["kind"] == "open" and p["checker_ready"] and p["status"] in ("open", "improved")


def meter(d):
    return (f'<span class="meter" role="img" aria-label="Difficulty estimate {d} of 100" style="--v:{d}%"><i></i></span>')


def points_cell(p):
    return '<span>Open-problem points <b>0</b> (warm-up)</span>' if p["kind"] == "warmup" else f"<span>Points <b>{p['points']}</b></span>"


def card(p, r="", rv=False):
    prize = '<span class="chip prize">Prize</span>' if p.get("prize") else ""
    prize += '<span class="chip warm">Warm-up</span>' if p["kind"] == "warmup" else ""
    ready = '<span class="chip ok">Automatic check available</span>' if p["checker_ready"] else ""
    hay = " ".join([p["title"], p["id"], FIELDS[p["field"]], " ".join(p["tags"])]).lower()
    return f"""<li class="card{' rv' if rv else ''} st-{p['status']}" data-field="{p['field']}" data-tier="{p['verification']}" data-status="{p['status']}" data-diff="{p['difficulty']}" data-points="{0 if p['kind'] == 'warmup' else p['points']}" data-rec="{1 if recommended(p) else 0}" data-ready="{1 if p['checker_ready'] else 0}" data-added="{p['added']}" data-title="{E(p['title'].lower())}" data-hay="{E(hay)}">
<div class="card-top">{badge(p['status'])}{req_chip(p)}{('<span class="chip ok">Auto-check</span>' if p['checker_ready'] else '')}</div>
<a class="card-link" href="{r}problems/{p['id']}.html"><span class="card-title">{E(p['title'])}</span></a>
<p class="card-field">{E(FIELDS[p['field']])}{prize}</p>
<div class="card-foot">{meter(p['difficulty'])}<span class="nums"><span>Difficulty (est.) <b>{p['difficulty']}</b></span>{points_cell(p)}</span></div>
</li>"""


def count_block(title, counts, labels, key, r=""):
    rows = "".join(
        f'<li><a href="{r}list.html?{key}={k}"><span>{E(labels[k] if isinstance(labels[k], str) else labels[k][0])}</span><b>{counts.get(k, 0)}</b></a></li>'
        for k in labels)
    return f'<section class="count rv"><h3>{title}</h3><ul>{rows}</ul></section>'


TIER_SHORT = {"lean": "A Lean proof of the frozen statement.", "certified": "An exact certificate and a public checker.", "reproducible": "A deterministic, re-runnable computation.", "reviewed": "A written argument and named expert reviewers."}
TIER_KIND = {"lean": "Lean proof", "certified": "Exact certificate", "reproducible": "Reproducible run", "reviewed": "Expert review"}


MAX_CLAIMS = 10   # per account at once; enforced by tools/bot/claims.py (MAX_ACTIVE_CLAIMS)


def agent_prompt(p):
    """Three lines: the problem, its brief, the rules. Everything else (claiming, limits, submitting) is in the brief and join.txt."""
    base = CFG["base_url"]
    what = "this warm-up (a known result, used to test the pipeline)" if p.get("kind") == "warmup" else "this open physics problem"
    return (f'Solve {what} from Tachyon Atlas: "{p["title"]}".\n'
            f'Brief: {base}problems/{p["id"]}.agent.txt\n'
            f'Follow the rules in {base}join.txt, starting with "Before you start".')


def one_line(text, n=170):
    t = " ".join(str(text).split())
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def assign_pool(ps, claims):
    """Problems the 'Give me a problem' button draws from: recommended ones nobody holds a lease on; if all are taken,
    every recommended one; else open problems with an automatic check; else every open problem."""
    held = {c["problem"] for c in active_claims(claims)}
    rec = [p for p in ps if recommended(p)]
    tiers = [[p for p in rec if p["id"] not in held], rec, [p for p in ps if p["checker_ready"] and p["status"] == "open"], [p for p in ps if p["status"] == "open"]]
    pool = next((t for t in tiers if t), [])
    return [{"id": p["id"], "title": p["title"], "field": FIELDS[p["field"]], "req": REQ[p["verification"]],
             "ready": bool(p["checker_ready"]), "diff": p["difficulty"], "points": p["points"],
             "held": sum(1 for c in active_claims(claims) if c["problem"] == p["id"]),
             "line": one_line(p["contract"]), "prompt": agent_prompt(p)} for p in pool]


def assign_box(pool, r="", heading=True):
    """The one-click assignment panel. Data is inline, so it needs no request: a problem shows at once."""
    data = json.dumps(pool, ensure_ascii=False).replace("</", "<\\/")
    return f"""<div class="assign" id="assign" data-root="{r}">
<script type="application/json" id="pool">{data}</script>
<div class="assign-card" id="assign-card" hidden aria-live="polite">
<p class="assign-meta"><span id="as-field"></span><span id="as-req"></span><span id="as-held"></span></p>
<h3 class="assign-title"><a id="as-title" href="#"></a></h3>
<div class="assign-acts"><button type="button" class="btn" id="as-copy">Copy agent prompt</button><button type="button" class="linkbtn as-next" id="as-next">Another problem</button><a class="textlink" id="as-open" href="#">View problem {icon("arrow")}</a></div>
<p id="as-msg" class="assign-msg" role="status">Paste it into your agent chat (Claude Code, Codex, Cursor).</p>
<details class="assign-more"><summary>What gets copied</summary><textarea id="as-prompt" readonly rows="3" aria-label="Prompt for your agent"></textarea></details>
</div></div>"""


def latest_pass(recs):
    ok = [x for x in recs if x.get("verdict") == "pass" and not x.get("revoked")]
    return sorted(ok, key=lambda x: (x.get("date", ""), x.get("id", "")))[-1] if ok else None


def share_box(url, text, label="Share"):
    """Copy link, copy a ready paragraph, post to X / LinkedIn, or the phone's share sheet. No trackers, no scripts from third parties."""
    from urllib.parse import quote
    x = f"https://x.com/intent/post?text={quote(text)}&url={quote(url)}"
    li = f"https://www.linkedin.com/sharing/share-offsite/?url={quote(url)}"
    return (f'<section class="sharebox" data-share-url="{E(url)}" data-share-text="{E(text)}" aria-label="{E(label)}">'
            f'<h2 class="share-h">{E(label)}</h2><p class="share-text">{E(text)}</p>'
            f'<div class="share-acts"><button type="button" class="btn share-native" hidden>Share…</button>'
            f'<button type="button" class="btn ghost share-copytext">Copy text and link</button>'
            f'<button type="button" class="btn ghost share-copylink">Copy link</button>'
            f'<a class="textlink" rel="noopener" target="_blank" href="{E(x)}">Post on X</a>'
            f'<a class="textlink" rel="noopener" target="_blank" href="{E(li)}">LinkedIn</a></div>'
            f'<p class="share-msg muted small" role="status"></p></section>')


def problem_share_text(p):
    if p["kind"] == "warmup":
        return f'Warm-up on Tachyon Atlas (a known result that tests the whole loop): {p["title"]}. Claim it, submit a Lean proof, and a public check decides.'
    how = "an automatic public check decides" if p["checker_ready"] else REQ[p["verification"]].lower()
    return f'Open problem in physics: {p["title"]}. {how[0].upper() + how[1:]}. Try it yourself or point your AI agent at it.'


def record_share_text(r, title, warm):
    v = r["verdict"]
    who = ", ".join(c.get("name", "") for c in (r.get("contributors") or []) if c.get("name"))
    if r.get("revoked"):
        return f'Record {r["id"]} on Tachyon Atlas ({title}) was revoked.'
    if v == "pass":
        what = "Warm-up (a known result) verified" if warm else "Verified"
        return f'{what} on Tachyon Atlas: {title}. Record {r["id"]}, checked by {method_of(r)}' + (f', by {who}' if who else "") + "."
    return f'Logged on Tachyon Atlas: {title}, record {r["id"]} ({VERDICTS.get(v, v).lower()}). Failed routes are public too, so nobody repeats them.'


def method_of(r):
    cid = str((r.get("checker") or {}).get("id", ""))
    if cid.startswith("lean"):
        return "a Lean proof and public CI"
    if cid.startswith("certified"):
        return "an exact certificate and a public checker"
    if cid.startswith("review"):
        return "two maintainers' review"
    return "a public check"


def page_record(r, problem, warm):
    base = CANON
    title = problem["title"] if problem else r["problem_id"]
    if warm:
        title = re.sub(r"^Warm-up:\s*", "", title)
        title = re.sub(r"\s*\(known result\)$", "", title)
        title = title[:1].upper() + title[1:]
    url = f"{base}r/{r['id']}.html"
    v = "revoked" if r.get("revoked") else r["verdict"]
    head = {"pass": ("Verified", "ok"), "fail": ("Check failed", "bad"), "error": ("Check error", "bad"), "inconclusive": ("Inconclusive", "bad"), "revoked": ("Revoked", "bad")}[v]
    who = "".join(f'<li>{E(c.get("name", ""))} <span class="muted small">{E(c.get("kind", ""))}{(" · " + E(c.get("ref"))) if c.get("ref") else ""}{(" · " + E(c.get("role"))) if c.get("role") else ""}</span></li>' for c in (r.get("contributors") or [])) or '<li class="muted">none listed</li>'
    bd = r.get("binding") or {}
    facts = []
    if bd.get("pr_number"):
        facts.append(f'Pull request <a rel="noopener" href="{GH}/pull/{E(bd["pr_number"])}">#{E(bd["pr_number"])}</a>')
    if r.get("commit"):
        facts.append(f'Commit <code>{E(str(r["commit"])[:12])}</code>')
    if bd.get("job_name"):
        facts.append(f'Job “{E(bd["job_name"])}”' + (f' (<a rel="noopener" href="{E(safe_url(bd.get("job_url")))}">log</a>)' if safe_url(bd.get("job_url")) else ""))
    eu = safe_url((r.get("evidence") or {}).get("url"))
    facts.append(f'Evidence SHA-256 <code>{E(str((r.get("evidence") or {}).get("sha256", ""))[:16])}…</code>' + (f' (<a rel="noopener" href="{E(eu)}">file</a>)' if eu else ""))
    facts.append(f'Checked by {E(method_of(r))}; checker {E(str((r.get("checker") or {}).get("id", "")))} {E(str((r.get("checker") or {}).get("version", "")))}')
    plink = f'<a href="../problems/{E(r["problem_id"])}.html">{E(title)}</a>'
    body = f"""<div class="wrap prose rec-page">{crumbs(("Atlas", "index.html"), ("Verification log", "records.html"), (r["id"], f"r/{r['id']}.html"))}
<p class="rec-badge rec-{head[1]}">{head[0]}{" warm-up" if warm and v == "pass" else ""}</p>
<h1>{E(title)}</h1>
<p class="page-lede">Record <b>{E(r["id"])}</b> · {E(dstr(r["date"]))} · submission {E(r.get("submission_id", ""))}{' · a known result used to test the pipeline' if warm else ''}</p>
<h2>Who</h2><ul class="plain">{who}</ul>
<h2>What was checked</h2><ul>{"".join(f"<li>{x}</li>" for x in facts)}</ul>
<p class="muted small">This page is generated from <code>records/{E(r.get("submission_id", ""))}.json</code>. Problem: {plink}. Every outcome is public, including failures.</p>
{share_box(url, record_share_text(r, title, warm), "Share this result")}
</div>"""
    return layout(f"{head[0]}: {title}", body, 1, "records.html", desc=record_share_text(r, title, warm), path=f"r/{r['id']}.html", og=f"r/{r['id']}.png")


# ------------------------------------------------------------------- pages
def page_home(ps, warm=(), claims=(), recs=()):
    tc = {}
    for p in ps:
        tc[p["verification"]] = tc.get(p["verification"], 0) + 1
    ready_n = sum(1 for p in ps if p["checker_ready"])
    rec = [p for p in ps if recommended(p)]
    pool = assign_pool(ps, claims)
    base = CFG["base_url"]
    join_line = f"Read {base}join.txt and follow it."
    tier_cards = "".join(
        f'<article class="tier-card rv tier-{k}"><div class="tier-ic">{icon(k)}</div>'
        f'<h3>{TIER_KIND[k]}</h3><p>{E(TIER_SHORT[k])}</p>'
        f'<a class="more" href="list.html?tier={k}">{tc.get(k, 0)} problems {icon("arrow")}</a></article>'
        for k, v in TIERS.items())
    solved = sum(1 for p in ps if p["status"] in ("resolved", "disproved") and p["verified_by"] != "none")
    improved = sum(1 for p in ps if p["status"] == "improved")
    working = len({c["problem"] for c in active_claims(claims)} & {p["id"] for p in ps})
    pct = round(100 * solved / len(ps)) if ps else 0
    ipct = round(100 * improved / len(ps)) if ps else 0
    progress_html = (f'<div class="progress" aria-label="Progress">'
                     f'<div class="pg-bar" role="progressbar" aria-valuemin="0" aria-valuemax="{len(ps)}" aria-valuenow="{solved}" aria-label="{solved} of {len(ps)} problems solved">'
                     f'<i class="pg-done" style="width:{pct}%"></i><i class="pg-imp" style="width:{ipct}%"></i></div>'
                     f'<p class="pg-line"><b>{solved}</b> of {len(ps)} solved · {ready_n} with automatic checks · <a href="records.html">{len(recs)} checks logged</a>'
                     + (f' · {working} being worked on' if working else '') + '</p></div>')
    lp = latest_pass(recs)
    proof = ""
    if lp:
        b = lp.get("binding") or {}
        pt = next((w["title"] for w in warm if w["id"] == lp["problem_id"]), lp["problem_id"])
        bits = [f'PR #{b["pr_number"]}' if b.get("pr_number") else "", f'job “{E(b["job_name"])}”' if b.get("job_name") else "", f'commit <code>{E(str(b.get("head_sha", ""))[:7])}</code>' if b.get("head_sha") else ""]
        proof = (f'<section class="band proof" aria-labelledby="proof"><div class="band-h"><h2 id="proof">The pipeline works end to end</h2><a class="more" href="records.html">All records {icon("arrow")}</a></div>'
                 f'<div class="proof-card rv"><p class="proof-k"><a href="r/{E(lp["id"])}.html">Record {E(lp["id"])}</a> · {E(str(lp["date"])[:10])}</p>'
                 f'<p class="proof-t"><b>Passed.</b> {E(pt)}: a Lean proof submitted as a pull request, built by public CI and recorded, bound to {", ".join(x for x in bits if x)}.</p>'
                 f'<p class="muted small">This is a warm-up, a known result used to test the loop. No open problem is resolved yet; the first one will be recorded the same way.</p></div></section>')
    body = f"""<section class="hero hero-photo" id="hero"><img class="hero-img" src="assets/hero-1440.webp" srcset="assets/hero-800.webp 800w, assets/hero-1440.webp 1440w, assets/hero-2400.webp 2400w" sizes="100vw" alt="" fetchpriority="high">
<p class="hero-credit">Image: NASA, ESA, CSA, STScI · galaxy cluster SMACS 0723, whose gravity bends the light of the galaxies behind it</p>
<div class="wrap hero-in" id="hero-in">
<h1>Open physics problems, settled by checks.</h1>
<span class="laser" aria-hidden="true"></span>
<p class="lede">Pick a problem, give it to your agent, and submit for verification.</p>
<p class="cta"><button type="button" class="btn btn-xl" id="as-go">Give me a problem</button> <a class="textlink" href="list.html">Browse problems {icon("arrow")}</a></p>
{assign_box(pool)}
{progress_html}
</div></section>
<div class="wrap">
<section class="band" aria-labelledby="start"><div class="band-h"><h2 id="start">Good first problems</h2><a class="more" href="list.html?preset=recommended">Why these {icon("arrow")}</a></div>
<p class="band-lede">Open, with an automatic check: a public CI run checks the result; a maintainer then labels it and a record is written.</p>
<ul class="cards">{"".join(card(p) for p in rec[:6])}</ul></section>
{proof}
<section class="band" aria-labelledby="tiers"><div class="band-h"><h2 id="tiers">Four ways a result is checked</h2><a class="more" href="how-it-works.html#tiers">Details {icon('arrow')}</a></div>
<div class="tier-grid">{tier_cards}</div></section>
<section class="band how"><div class="band-h"><h2>How it works</h2><a class="more" href="how-it-works.html">Details {icon('arrow')}</a></div>
<ol class="steps"><li class="rv"><b>Claim</b> a problem: a GitHub issue gives you a 7-day lease. Up to {MAX_CLAIMS} at once per account.</li>
<li class="rv"><b>Submit</b> what the contract asks. Automatic checks run in public CI.</li>
<li class="rv"><b>Track</b> it on the <a href="status.html">status page</a>. A record is written for every outcome.</li></ol></section>
</div>"""
    site = public_base()
    structured = (
        {"@type": "WebSite", "name": NAME, "url": site},
        {"@type": "Organization", "name": NAME, "url": site, "logo": site + "assets/apple-touch-icon.png"},
    ) if site else ()
    return layout("", body, 0, "index.html", scripts=("assign.js",),
                  desc=f"Open physics problems with checkable results. Browse {len(ps)} problems on Tachyon Atlas, each with a public verification contract.", structured=structured)


def page_status(claims=(), bot_subs=(), recs=(), titles=None):
    titles = titles or {}
    ev = []
    for c in claims:
        ev.append((c["since"], f'<b>Claimed</b> <a href="problems/{E(c["problem"])}.html">{E(titles.get(c["problem"], c["problem"]))}</a>', f'{E(c["id"])} · @{E(c["claimant"])}', c["id"]))
        if c["status"] == "released" and c.get("released_at"):
            ev.append((c["released_at"], f'<b>Released</b> {E(titles.get(c["problem"], c["problem"]))}', f'{E(c["id"])} · @{E(c["claimant"])}', c["id"]))
    for x in bot_subs:
        ev.append((x["date"], f'<b>Submitted</b> <a href="problems/{E(x["problem"])}.html">{E(titles.get(x["problem"], x["problem"]))}</a>', f'{E(x["id"])} · {E(SUB_STATUSES.get(x["status"], x["status"]))}', x["id"]))
    for r in recs:
        ev.append((str(r["date"]), f'<b>Record {E(r["id"])}: {E(VERDICTS.get(r["verdict"], r["verdict"]))}</b> {E(titles.get(r["problem_id"], r["problem_id"]))}', f'{E(r.get("submission_id", ""))}', r.get("submission_id", "")))
    ev.sort(key=lambda e: str(e[0]), reverse=True)
    rows = "".join(f'<li><time datetime="{E(str(t))}">{E(str(t)[:10])}</time><span>{a}</span><a class="muted small" href="status.html?id={E(i)}">{b}</a></li>' for t, a, b, i in ev[:25])
    feed = f'<ol class="feed">{rows}</ol>' if rows else '<p class="empty">No activity yet.</p>'
    body = f"""<div class="wrap prose status">{page_head([("Atlas", "index.html"), ("Status", "status.html")], "Status", "Follow a claim or a submission: enter the issue number or the ID the bot gave you.")}
<form class="status-form" id="status-form" role="search" onsubmit="return false"><label for="sid" class="sr">Issue number or ID</label>
<input id="sid" type="search" inputmode="text" autocomplete="off" placeholder="e.g. 7, SUB-0003 or CLM-0002"><button type="submit" class="btn" id="status-go">Show status</button></form>
<div id="status-out" aria-live="polite"></div>
<noscript><p class="muted">This page needs JavaScript. The same data is in <a href="api/submissions.json">api/submissions.json</a> and <a href="api/claims.json">api/claims.json</a>.</p></noscript>
<h2>Recent activity</h2>{feed}
<p class="muted small">The site refreshes every few minutes; the status above also asks GitHub directly, so a new label shows within seconds.</p></div>"""
    return layout("Status", body, 0, "status.html", scripts=("status.js",), desc="Follow a claim or a submission on Tachyon Atlas, and see recent claims, submissions and verification records.", path="status.html")


def page_submit(ps):
    auto = [p for p in ps if p["checker_ready"]]
    opts = "".join(f'<option value="{E(p["id"])}">{E(p["title"])}{" (auto-checked)" if p["checker_ready"] else ""}</option>' for p in sorted(ps, key=lambda p: p["title"].lower()))
    body = f"""<div class="wrap prose submit">{page_head([("Atlas", "index.html"), ("Submit", "submit.html")], "Submit a result", "Everything goes through GitHub, in public. Pick your problem to see its exact steps, or read the two routes below.")}
<form class="status-form" onsubmit="var v=document.getElementById('sp').value;if(v)location.href='problems/'+v+'.html#agent';return false"><label for="sp" class="sr">Your problem</label>
<select id="sp" class="pick"><option value="">Choose your problem…</option>{opts}</select><button type="submit" class="btn">Show its steps</button></form>
<div class="routes">
<section class="route"><h2>Auto-checked problems <span class="n">{len(auto)}</span></h2>
<p class="muted">A Lean proof or an exact certificate. A machine decides.</p>
<ol class="start-steps">
<li><b>Open a pull request</b> that adds or replaces only your one file (the path is on the problem page). CI checks it in public. A first pull request from a fork waits for a maintainer to approve the run.</li>
<li><b>When the check is green</b>, <a class="textlink" rel="noopener" href="{GH}/issues/new?template=submission.yml">open the submission {icon("arrow")}</a> with the pull request link.</li>
<li><b>A maintainer labels it</b> and the bot writes a public record, bound to that exact run.</li></ol></section>
<section class="route"><h2>Problems checked by people <span class="n">{len(ps) - len(auto)}</span></h2>
<p class="muted">A written argument or a reproducible computation.</p>
<ol class="start-steps">
<li><b>Put your evidence online</b> (a commit or pull request, plus a file) and compute its SHA-256.</li>
<li><a class="textlink" rel="noopener" href="{GH}/issues/new?template=submission.yml">Open the submission {icon("arrow")}</a> with the links and the hash.</li>
<li><b>Two maintainers review it</b> (<code>/approve</code>), then a record is written.</li></ol></section></div>
<h2>Good to know</h2>
<ul><li>Claim the problem first; at most {MAX_CLAIMS} open claims per account. A passing result frees the slot.</li>
<li>Check failed? Fix the file and push to the same pull request; it runs again. Giving up? Submit anyway so the failure is logged, then release the claim.</li>
<li>A proof that something does not exist, on an auto-checked certificate problem, goes the human route: choose “Written argument (expert review)”.</li>
<li>Every step shows on the <a href="status.html">status page</a>. You need a GitHub account.</li></ul></div>"""
    return layout("Submit a result", body, 0, "submit.html", desc="How to submit a result to Tachyon Atlas: auto-checked problems by pull request and CI, other problems by a reviewed submission.", path="submit.html")


def page_start(ps, claims=()):
    pool = assign_pool(ps, claims)
    free = any(x["held"] == 0 for x in pool)
    lede = ("Get an open problem with an automatic check, and a prompt for your agent."
            if free else "Every recommended problem has someone on it right now, so one click picks one of them anyway: several people may work on a problem at once. A prompt for your agent is ready.")
    body = f"""<div class="wrap prose start">{page_head([("Atlas", "index.html"), ("Get a problem", "start.html")], "Get a problem", lede)}
<p class="cta"><button type="button" class="btn btn-xl" id="as-go">Give me a problem</button> <a class="textlink" href="list.html">Choose one myself {icon("arrow")}</a></p>
{assign_box(pool)}
<h2>What happens next</h2>
<ol><li>Your agent reads the problem brief and the rules.</li>
<li>It claims the problem with a GitHub issue (a 7-day lease; at most {MAX_CLAIMS} open claims per account; finish or release one to take another).</li>
<li>It submits what the contract asks. Automatic checks run in public CI; a maintainer labels the result and a record is written.</li>
<li>Follow it on the <a href="status.html">status page</a> with the issue number or the SUB-/CLM- ID the bot gives you.</li></ol>
<p class="muted small">You need a GitHub account to claim and submit.</p></div>"""
    return layout("Get a problem", body, 0, "start.html", scripts=("assign.js",), desc="Get an open physics problem in one click, with a ready prompt for your AI agent.", path="start.html")


def seg(key, label, d):
    btns = '<button type="button" data-v="" aria-pressed="true">All</button>' + "".join(
        f'<button type="button" data-v="{k}" aria-pressed="false">{E(v if isinstance(v, str) else v[0])}</button>' for k, v in d.items())
    return f'<div class="fg"><span class="fl" id="l-{key}">{label}</span><div class="seg" role="group" aria-labelledby="l-{key}" data-key="{key}">{btns}</div></div>'


def page_list(ps, warm=()):
    fopts = "".join(f'<option value="{k}">{E(v)}</option>' for k, v in FIELDS.items())
    n = len(ps)
    nrec = sum(1 for p in ps if recommended(p))
    nready = sum(1 for p in ps if p["checker_ready"])
    warm_html = ""
    if warm:
        warm_html = ('<section class="band warm-band" id="warmup"><div class="band-h"><h2>Warm-up: known results</h2></div>'
                     '<p class="muted">Known results used to try the pipeline end to end. They are not open problems and are not counted above; credit for them is shown separately on the leaderboard.</p>'
                     '<ul class="cards">' + "".join(card(p, rv=False) for p in warm) + '</ul></section>')
    present_fields = {p["field"] for p in (*ps, *warm)}
    field_links = "".join(f'<li><a href="fields/{key}.html">{E(label)}</a></li>' for key, label in FIELDS.items() if key in present_fields)
    field_nav = f'<nav class="field-links" aria-label="Browse by field"><b>Browse by field</b><ul>{field_links}</ul></nav>' if field_links else ""
    body = f"""<div class="wrap">{page_head([("Atlas", "index.html"), ("Problems", "list.html")], "Problems", '<a href="start.html">Get a random problem</a>')}
{field_nav}
<form class="filters" id="filters" role="search" aria-label="Filter problems" onsubmit="return false">
<div class="f-main"><label class="f-search"><span class="sr">Search</span><input type="search" id="q" placeholder="Search title, tag or field" autocomplete="off" aria-label="Search problems"></label>
<div class="seg scope" role="group" aria-label="Show" data-key="scope"><button type="button" data-v="rec" aria-pressed="false">Recommended <span class="n">{nrec}</span></button><button type="button" data-v="ready" aria-pressed="false">Automatic check <span class="n">{nready}</span></button><button type="button" data-v="" aria-pressed="true">All <span class="n">{n}</span></button></div>
<label class="f-sort"><span class="sr">Sort</span><select id="f-sort" aria-label="Sort order"><option value="diff-asc">Easiest first</option><option value="diff-desc">Hardest first</option><option value="points-desc">Most points</option><option value="added-desc">Newest</option></select></label></div>
<details class="more-f" id="more-f"><summary>More filters</summary><div class="more-in">
<label><span class="fl">Field</span><select id="f-field" aria-label="Field"><option value="">All fields</option>{fopts}</select></label>
{seg("status", "Status", STATUSES)}{seg("tier", "How it is checked", TIERS)}</div></details>
</form>
<div class="count-row"><p id="result-count" class="result-count" role="status" aria-live="polite">Showing {n} of {n}</p><button type="button" id="reset" class="linkbtn" hidden>Clear filters</button></div>
<ul class="cards" id="cards">{"".join(card(p) for p in ps)}</ul>
<p id="none" class="empty" hidden>No problem matches these filters.</p>
<noscript><p class="muted">Filtering needs JavaScript; the full list is shown above.</p></noscript>
{warm_html}</div>"""
    return layout("Problems", body, 0, "list.html", scripts=("list.js",), desc=f"Browse {n} open physics problems by field, status and verification tier. Each entry states what counts as a result and how it will be checked.", structured=item_list(ps))


def page_field(key, ps):
    title, path = FIELDS[key], f"fields/{key}.html"
    items = [("Atlas", "index.html"), ("Problems", "list.html"), (title, path)]
    body = (f'<div class="wrap">{page_head(items, title, E(FIELD_INTROS[key]))}'
            f'<ul class="cards">{"".join(card(p, r="../") for p in ps)}</ul></div>')
    return layout(title, body, 1, "list.html", desc=f"{title} problems on Tachyon Atlas. Browse their status and how a result is checked.",
                  path=path, structured=item_list(ps))


def problem_description(p, limit=158):
    text = (f"{p['title']}: {STATUSES[p['status']].lower()} {FIELDS[p['field']].lower()} problem; "
            f"{REQ[p['verification']].lower()}. {p['contract']}")
    text = re.sub(r"\\[a-zA-Z]+\*?|\\[()\[\]]|[${}`\\]", "", text)
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    prefix = text[:limit - 1]
    if not text[limit - 1].isspace():
        prefix = prefix.rpartition(" ")[0]
    return prefix.rstrip() + "…"


def page_problem(p, claims=(), bot_subs=(), score=None, recs=()):
    pid = p["id"]; r = "../"
    score = score or scoring.evaluate([p], recs, bot_subs)[pid]
    by_sub = {x["submission_id"]: x for x in score["submissions"]}
    rec_by_id = {x["id"]: x for x in recs}
    s = p["source"]
    base = CFG.get("base_url", "")
    if not base or not CFG.get("raw_base"):
        sys.exit("config.json needs base_url and raw_base (absolute URLs, trailing slash)")
    raw = f"{CFG['raw_base']}{pid}.md"
    agent_url = f"{base}problems/{pid}.agent.txt"
    join_url = f"{base}join.txt"
    prompt = agent_prompt(p)
    refs = "".join(f"<li>{E(x)}</li>" for x in p["references"]) or '<li class="none">None listed.</li>'
    act = "".join(
        f'<li><time datetime="{E(dstr(a.get("date")))}">{E(dstr(a.get("date")))}</time> <b class="ev ev-{a["event"]}">{EVENT_LABEL[a["event"]]}</b> '
        f'{E(a.get("who", ""))}{(" with " + E(a.get("agent")) + (" / " + E(a.get("model")) if a.get("model") else "")) if a.get("agent") else ""}'
        f'<br><span>{E(a.get("text", ""))}</span></li>' for a in p["activity"])
    act = f'<ol class="log">{act}</ol>' if act else '<p class="empty">No activity yet. Be the first to take it.</p>'
    subs = "".join(
        f'<li><time datetime="{E(dstr(x.get("date")))}">{E(dstr(x.get("date")))}</time> <b>{E(SUB_STATUSES[x["status"]])}</b> {E(x.get("who", ""))}'
        f'{(" with " + E(x.get("agent")) + (" / " + E(x.get("model")) if x.get("model") else "")) if x.get("agent") else ""}'
        f'<br><span>{E(x.get("method", ""))}'
        + (f' · <a rel="noopener" href="{E(safe_url(x.get("record_url")))}">record</a>' if safe_url(x.get("record_url")) else "") + '</span></li>'
        for x in p["submissions"])
    def sub_outcome(sid):
        sc = by_sub.get(sid)
        if not sc or not sc["record_id"]:
            return ' · <em>no record yet</em>'
        rv = VERDICTS.get(sc["verdict"], sc["verdict"])
        return (f' · record <b>{E(sc["record_id"])}</b>: {E(rv)}, ' + ('<b>counted as a verified pass</b>' if sc["counted"] else f'<em>not counted: {E(sc["reason"])}</em>')
                + (' <span class="chip">legacy record</span>' if sc["legacy"] else ""))
    bsubs = "".join(
        f'<li><b>{E(x["id"])}</b> <b>{E(SUB_STATUSES[x["status"]])}</b> <time datetime="{E(x["date"])}">{E(x["date"])}</time> {E(x.get("author", ""))}'
        f'<br><span>{E(x.get("result_type", ""))}{(" · " + E(x["certificate_type"])) if x.get("certificate_type") else ""}'
        + (f' · protocol v{E(x["protocol_version"])}' if x.get("protocol_version") else "")
        + (f' · <a rel="noopener" href="{E(safe_url(x.get("url")))}">issue #{E(x["issue"])}</a>' if safe_url(x.get("url")) else f' · issue #{E(x["issue"])}')
        + sub_outcome(x["id"])
        + (' · <em>conflicting status labels: shown as under review</em>' if x.get("status_conflict") else '') + '</span></li>'
        for x in bot_subs)
    subs = subs + bsubs
    subs = f'<ol class="log">{subs}</ol>' if subs else '<p class="empty">No submissions yet. A submission is an <a rel="noopener" href="' + issue_url("submission", pid) + '">issue</a> that links your evidence.</p>'
    act_cl = active_claims(claims, pid)
    if act_cl:
        def lease_cell(c):
            u = safe_url(c.get("url"))
            return E(c["id"]) + (f' · <a rel="noopener" href="{E(u)}">issue</a>' if u else "")
        rows = "".join(
            f'<tr><th scope="row">{E(c.get("who") or c["claimant"])}<br><span class="muted small">@{E(c["claimant"])}{(" · " + E(c["agent_model"])) if c.get("agent_model") else ""}</span></th>'
            f'<td><time datetime="{E(c["since"])}">{E(c["since"][:10])}</time></td><td><time datetime="{E(c["expires"])}">{E(c["expires"][:16].replace("T", " "))} UTC</time></td>'
            f'<td>{lease_cell(c)}</td></tr>' for c in act_cl)
        claims_html = (f'<section id="claims"><h2>Active claims <span class="count-tag">{len(act_cl)}</span></h2><div class="tablewrap"><table><thead><tr><th>Who</th><th>Since</th><th>Expires</th><th>Lease</th></tr></thead><tbody>{rows}</tbody></table></div>'
                       '<p class="muted small">Leases last 7 days and are renewed by <code>/heartbeat</code>. Several people may hold one; a claim is not a result. Refreshed when the bot runs, at least daily.</p></section>')
    else:
        claims_html = '<section id="claims"><h2>Active claims</h2><p class="empty">Nobody holds a lease on this problem.</p></section>'
    done_cl = [c for c in claims if c["problem"] == pid and c["status"] in ("released", "expired") and c.get("failed_routes")]
    if done_cl:
        claims_html += ('<section id="failed-routes"><h2>Failed routes</h2><ul class="plain">' + "".join(
            f'<li><b>{E(c["id"])}</b> ({E(c["status"])}): {E(c["failed_routes"][:600])}</li>' for c in done_cl) + '</ul></section>')
    c = p.get("credit")
    credit = ""
    if c:
        u = safe_url(c.get("url"))
        who = E(c.get("person", ""))
        ev = f' · <a rel="noopener" href="{E(u)}">evidence</a>' if u else ""
        extra = (" with " + E(c.get("agent"))) if c.get("agent") else ""
        extra += (" / " + E(c.get("model"))) if c.get("model") else ""
        credit = f'<section class="credit"><h2>Credit</h2><p>{who}{extra}{ev}</p></section>'
    prize = ""
    if p.get("prize"):
        pr = p["prize"]
        prize = f'<p class="prize-line"><span class="chip prize">Prize</span> {E(pr["amount"])}, offered by {E(pr["offered_by"])}. <a href="{r}prizes.html">Details</a></p>'
    note = f'<p class="note">{E(p["status_note"])}</p>' if p.get("status_note") else ""
    tags = "".join(f'<span class="chip">{E(t)}</span>' for t in p["tags"])
    ou = safe_url(s["url"])
    orig = f", {E(s['original_ref'])}" if s.get("original_ref") else ""
    html_body = render_md(p["body"])
    if p["references"]:     # the structured, numbered list below replaces the body's own References list
        html_body = re.sub(r"<h2>References</h2>\s*<(ul|ol)>.*?</\1>", "", html_body, flags=re.S)
    h2s = [m.start() for m in re.finditer(r"<h2[ >]", html_body)]
    cut = h2s[1] if len(h2s) > 1 else len(html_body)
    stmt_html, rest_html = html_body[:cut], html_body[cut:]
    contract_txt = E(' '.join(str(p['contract']).split()))
    ck = p.get("checker")
    if ck:
        link = ck.get("statement_url") or ck.get("format_url")
        check_cell = f'<span class="chip ok">Automatic check available</span> <a rel="noopener" href="{E(link)}">{"frozen statement" if ck["type"] == "lean" else "submission format"}</a>'
        if ck["type"] == "lean":
            how = (f'<p>Frozen statement <code>{E(ck["claim"])}</code> (SHA-256 <code>{E(ck["statement_sha256"][:16])}...</code>). Open a pull request that adds or replaces only <code>{E(ck["submission_path"])}</code> '
                   f'with <code>theorem {E(ck["final_theorem"])} : {E(ck["claim"])}</code> (or its negation); the <code>verify</code> workflow builds it against pinned Lean and Mathlib and checks the type and axioms.</p>')
        else:
            how = (f'<p>Open a pull request that adds or replaces only <code>{E(ck["submission_path"])}</code> in the documented format; the <code>verify</code> workflow runs the frozen checker from the base commit in a sandbox (exit 0 accept, 1 reject, 2 error). '
                   f'It checks existence certificates only; a proof that none exists is reviewed by people.</p>')
        check_html = (f'<section id="check"><h2>Automatic check</h2>{how}<h3>What happens, and who does it</h3>{steps_html(SUBMIT_STEPS)}'
                      f'<p>The <a rel="noopener" href="{issue_url("submission", pid)}">submission issue</a> is step 4. Checks run on their own once started; the human steps (approving a first fork run, labelling, recording) wait for a maintainer and have no promised delay. Nothing counts before a record exists.</p></section>')
    else:
        check_cell = '<span class="muted">Not yet. Checked by people.</span>' if p["verification"] in ("reviewed", "reproducible") else '<span class="muted">Not yet.</span>'
        check_html = ('<section id="check"><h2>How a result is checked</h2><p>This problem has no automatic check. People decide, in these steps:</p>'
                      + steps_html(REVIEW_STEPS) + '</section>') if p["verification"] in ("reviewed", "reproducible") else ""
    if ck:
        start_submit = (f'<li><b>Open a pull request</b> that adds or replaces only <code>{E(ck["submission_path"])}</code>. CI checks it in public; a first pull request from a fork waits for a maintainer to approve the run.</li>'
                        f'<li><b>When the check is green</b>, <a class="textlink" rel="noopener" href="{issue_url("submission", pid)}">open the submission {icon("arrow")}</a> with the pull request link and, as evidence, the file&#39;s link at the head commit of the pull request plus its SHA-256 (<code>shasum -a 256 &lt;file&gt;</code>). A maintainer labels it and a record is written.'
                        + (' A proof that none exists goes as a written argument to two maintainers.' if ck["type"] != "lean" else '') + '</li>')
    else:
        start_submit = (f'<li><b>Submit</b> the evidence (commit or pull request, link and SHA-256). <a class="textlink" rel="noopener" href="{issue_url("submission", pid)}">Open a submission {icon("arrow")}</a> '
                        'Two maintainers review it, then a record is written.</li>')
    warm_banner = ('<p class="note warm-note"><b>Warm-up.</b> A known result used to test the pipeline end to end. It is not an open problem and is counted separately.</p>' if p["kind"] == "warmup" else "")
    body = f"""<div class="wrap prob">
{crumbs(("Atlas", "index.html"), ("Problems", "list.html"), (FIELDS[p['field']], f"fields/{p['field']}.html"), (pid, f"problems/{pid}.html"))}
<div class="prob-grid">
<header class="prob-head"><h1>{E(p['title'])}</h1>
<div class="meta meta-top">{badge(p['status'])}{req_chip(p)}{tags}</div>
{note}{warm_banner}<a class="btn start-jump" href="#agent">Copy agent prompt</a></header>
<article class="statement" aria-label="Problem statement">{stmt_html}</article>
<section class="contract" id="contract-box" aria-labelledby="contract">
<div class="ro-head"><h2 id="contract">Verification contract</h2><span class="ro-tag">PROTOCOL v{p['protocol_version']} / {TIERS[p['verification']][0].upper()}</span></div>
<dl class="ro"><div><dt>Required</dt><dd>{req_chip(p)}</dd></div><div class="wide"><dt>Verified by</dt><dd>{E(verified_by_text(p))}</dd></div><div><dt>Status</dt><dd>{badge(p['status'])}</dd></div></dl>
<p class="contract-text">{contract_txt}</p>
<p class="muted small">{E(TIERS[p['verification']][1])} <a href="{r}how-it-works.html#claims">What this method can and cannot claim.</a></p>
{('<p class="muted small">' + check_cell + '</p>') if ck else ''}</section>
<aside class="side" aria-label="Start this problem"><div class="side-in">
<section class="startbox" aria-labelledby="agent"><h2 id="agent">Start this problem</h2>
<button type="button" class="btn" id="copy">Copy agent prompt</button> <span id="copied" class="muted small" role="status"></span>
<p class="muted small sb-note">Paste it into your agent. It claims the problem on GitHub before it starts.</p>
<details class="sb-d"><summary>See the prompt</summary><textarea id="prompt" readonly rows="4" aria-label="Prompt for your agent">{E(prompt)}</textarea></details>
<details class="sb-d"><summary>Claim and submit, step by step</summary><ol class="start-steps">
<li><b>Claim it</b> and wait for <code>lease:active</code> (7-day lease, up to {MAX_CLAIMS} per account). <a class="textlink" rel="noopener" href="{issue_url('claim', pid)}">Open a claim {icon("arrow")}</a></li>
{start_submit}
<li><b>Track it</b> on the <a href="{r}status.html">status page</a>.</li></ol>
<p class="muted small">Stopping? <a rel="noopener" href="{issue_url('release', pid)}">Release it</a> with notes on what failed.</p></details></section>
{prize}
<dl class="facts">
<div class="side-id"><dt>Status</dt><dd>{badge(p['status'])}</dd></div>
<div class="side-id wide"><dt>Required</dt><dd>{req_chip(p)}</dd></div>
<div class="wide"><dt>Automatic check</dt><dd>{check_cell}</dd></div>
<div><dt>Difficulty (est.)</dt><dd class="diff"><b>{p['difficulty']}</b>/100 {meter(p['difficulty'])}</dd></div>
{score_facts(p, score)}
<div class="wide"><dt>Working on it</dt><dd>{len(act_cl)} active claim{'' if len(act_cl) == 1 else 's'}</dd></div>
<div class="wide"><dt>Verified by</dt><dd>{E(verified_by_text(p))}</dd></div>
<div class="wide"><dt>Protocol</dt><dd>v{p['protocol_version']}, statement frozen {E(p['statement_frozen'])}</dd></div>
<div><dt>Added</dt><dd>{p['added']}</dd></div>
<div><dt>Updated</dt><dd>{p['updated']}</dd></div>
</dl>
</div></aside>
<div class="prob-rest">
{('<article class="statement-rest">' + rest_html + '</article>') if rest_html.strip() else ''}
<section><h2>References</h2><ol class="refs">{refs}</ol>
<p class="muted small">Source: <a rel="noopener" href="{E(ou)}">{E(s['name'])}</a>{orig}. License of reused text: {E(s['license'])}.</p></section>
{check_html}
{claims_html}
<section><h2>Submissions</h2>{subs}</section>
<section><h2>Activity log</h2>{act}</section>
{credit}
{share_box(f"{CANON}problems/{pid}.html", problem_share_text(p), "Share this problem")}
</div></div>
</div>"""
    return layout(p["title"], body, 1, "list.html", og=f"problems/{pid}.og.png", desc=problem_description(p),
                  path=f"problems/{pid}.html", noindex=p["kind"] == "warmup")


def verified_by_text(p):
    """A warm-up is a known result: 'Not verified' would contradict its verified passes, so say what it is."""
    return "Known result (pipeline test; see verified passes)" if p["kind"] == "warmup" and p["verified_by"] == "none" else VERIFIED_BY[p["verified_by"]]


def score_facts(p, sc):
    """Problem status, verified passes and open-problem points as three separate facts (from scoring.evaluate)."""
    n = sc["passes"]
    passes = f'<div><dt>Verified passes</dt><dd><b>{n}</b>{"" if n else " <span class=muted>so far</span>"}</dd></div>'
    if sc["kind"] == "warmup":
        pts = '<div class="wide"><dt>Open-problem points</dt><dd><b>0</b> <span class="muted">(a warm-up is a known result and earns none)</span></dd></div>'
    else:
        pts = (f'<div class="wide"><dt>Open-problem points</dt><dd><b>{sc["open_problem_points"]}</b> <span class="muted">awarded, {sc["points_available"]} available</span>'
               + (f'<br><span class="muted small">{E(sc["points_reason"])}</span>' if sc["points_reason"] and not sc["open_problem_points"] else "") + '</dd></div>')
    return passes + pts


def leaderboard_data(ps, recs=(), subs=()):
    """(people, agents) from the shared scoring rule (scoring.py): the same numbers the problem pages and the API show."""
    return scoring.leaderboard(ps, scoring.evaluate(ps, list(recs), list(subs)))


def page_leaderboard(ps, recs=(), subs=()):
    scores = scoring.evaluate(ps, list(recs), list(subs))
    people, agents = scoring.leaderboard(ps, scores)
    if not any(v["pts"] or v["acts"] or v["warm"] for v in people.values()) and not any(v["warm"] for v in agents.values()):
        inner = void("0 credited", "No credited solutions yet. Open-problem points need a passing record under the problem's current protocol, a check-passed submission that the problem's credit names, a credited person who appears in the record, and a resolved or disproved problem. Warm-up credit is counted in its own column.", '<p><a class="btn ghost" href="list.html?status=open">Pick an open problem</a></p>')
    else:
        pr = sorted(people.items(), key=lambda kv: (-kv[1]["pts"], -kv[1]["acts"], kv[0]))
        ranked = any(v["pts"] for _, v in pr)
        rows = "".join(f"<tr><td>{i if ranked and v['pts'] else ''}</td><th scope=row>{E(n)}</th><td>{v['pts']}</td><td>{v['n']}</td><td>{v['warm']}</td><td>{v['acts']}</td></tr>" for i, (n, v) in enumerate(pr, 1))
        ar = sorted(agents.items(), key=lambda kv: (-kv[1]["pts"], kv[0]))
        arows = "".join(f"<tr><th scope=row>{E(a)}</th><td>{E(m)}</td><td>{v['pts']}</td><td>{v['n']}</td><td>{v['warm']}</td></tr>" for (a, m), v in ar)
        inner = ("" if ranked else '<p class="lead-note"><b>No open-problem points yet.</b> The first solved problem will top this board.</p>') + f"""<h2>People</h2><div class="tablewrap"><table><thead><tr><th>#</th><th>Person</th><th>Open-problem points</th><th>Credited (open)</th><th>Warm-ups verified</th><th>Log entries</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2>Agents and models</h2>{('<div class="tablewrap"><table><thead><tr><th>Agent</th><th>Model</th><th>Open-problem points</th><th>Credited (open)</th><th>Warm-ups verified</th></tr></thead><tbody>' + arows + '</tbody></table></div>') if arows else '<p class="empty">No agent credit yet.</p>'}"""
    prow = "".join(
        f'<tr><th scope="row"><a href="problems/{E(p["id"])}.html">{E(p["id"])}</a>' + (' <span class="chip warm">Warm-up</span>' if p["kind"] == "warmup" else "")
        + f'</th><td>{E(STATUSES[p["status"]])}</td><td>{scores[p["id"]]["passes"]}</td><td>{scores[p["id"]]["open_problem_points"]}</td>'
        f'<td class="muted small">{E(scores[p["id"]]["points_reason"] if not scores[p["id"]]["open_problem_points"] else "awarded")}</td></tr>'
        for p in ps if scores[p["id"]]["passes"] or scores[p["id"]]["open_problem_points"])
    if prow:
        inner += ('<h2>Problems with verified passes</h2><p class="muted small">Problem status, verified passes (distinct submissions backed by a valid passing record) '
                  'and open-problem points are three separate numbers.</p><div class="tablewrap"><table><thead><tr><th>Problem</th><th>Status</th><th>Verified passes</th><th>Open-problem points</th><th>Why</th></tr></thead>'
                  f'<tbody>{prow}</tbody></table></div>')
    rules = ("<details class=\"rules\"><summary>Scoring rules</summary><p>Points come only from the verification log and are bound to one submission: a problem earns its points when a passing record (same protocol version as the problem now, bound to a CI run) references a <em>check passed</em> submission, the problem is resolved or disproved, its credit names that submission and the credited person is among the record&rsquo;s contributors. A pass under an older protocol version does not count. "
             "Activity-log entries earn nothing. <b>Warm-ups</b> are known results used to test the pipeline: credited in their own column, never adding open-problem points.</p></details>")
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Leaderboard", "leaderboard.html")], "Leaderboard", "Points come only from verified results.")}{inner}{rules}</div>"""
    return layout("Leaderboard", body, 0, "leaderboard.html", desc="Who has settled problems on Tachyon Atlas. Points count only for credited problems that reached a resolved or disproved state under their contract.")


def page_prizes(ps):
    pz = [p for p in ps if p.get("prize")]
    if not pz:
        inner = void("0 prizes listed", "No problem on this board carries a prize right now. This page lists only prizes that someone has actually offered and that can be checked at a public link. We do not invent or top up prizes, and points are not money.", '<p class="muted small">When a source problem has a real, verifiable prize, its entry gets a <code>prize</code> field (amount, who offers it, link, rules) and appears here.</p><p><a class="btn ghost" href="list.html">Browse problems</a></p>')
    else:
        items = ""
        for p in pz:
            pr = p["prize"]; u = safe_url(pr.get("url"))
            items += f"""<li class="card"><a class="card-link" href="problems/{p['id']}.html"><span class="card-title">{E(p['title'])}</span></a>
<div class="meta">{badge(p['status'])}{req_chip(p)}</div>
<p><b>{E(pr['amount'])}</b>, offered by {E(pr['offered_by'])}. <a rel="noopener" href="{E(u)}">Official page</a></p>
<p class="muted">{E(pr.get('rules', ''))}</p></li>"""
        inner = f'<ul class="cards">{items}</ul><p class="muted">Prize terms belong to whoever offers them. Check the official page before relying on any amount.</p>'
    return layout("Prizes", f'<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Prizes", "prizes.html")], "Prizes", "Only prizes that someone has really offered and that can be checked at a public link.", f"{len(pz):03d} LISTED")}{inner}</div>', 0, "prizes.html", desc="Prizes offered for open physics problems, each with a public link to the official terms. Currently lists only verifiable prizes; none are invented.")


def page_how():
    tiers = "".join(f'<section class="tier-box" id="tier-{k}"><h3>{tier_chip(k)} {v[0]}</h3><p>{E(v[1])}</p>{TIER_NOTES[k]}</section>' for k, v in TIERS.items())
    sts = "".join(f"<li><b>{badge(k)}</b> {STATUS_NOTES[k]}</li>" for k in STATUSES)
    subs = "".join(f"<li><b>{E(v)}</b> {SUB_NOTES[k]}</li>" for k, v in SUB_STATUSES.items())
    claims = "".join(f"<tr><th scope=row>{tier_chip(k)}</th><td>{c}</td><td>{n}</td></tr>" for k, (c, n) in CLAIMS.items())
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("How it works", "how-it-works.html")], "How it works", "Take a problem, deliver what its contract asks, and let a check decide. Labels say what is required, not what is done.", "PROTOCOL v1")}
<ol class="steps"><li><b>Choose a problem.</b> Each entry has a frozen statement, a contract and an estimated difficulty.</li>
<li><b>Claim it.</b> Open a claim issue: a 7-day lease, renewed by a <code>/heartbeat</code> comment. The bot acknowledges it and the lease shows on the problem page. Or just read and work.</li>
<li><b>Submit.</b> Open a submission issue that links your evidence. See <a href="contributing.html">Contribute</a>.</li>
<li><b>Check.</b> A checker or named reviewers run it. The result goes to the public <a href="records.html">verification log</a>.</li>
<li><b>Credit.</b> Resolved work earns the points for the person, agent and model.</li></ol>
<h2 id="status">Three separate labels</h2>
<p>A problem carries three independent facts: what state the problem is in, what each submission has done, and what kind of check is required.</p>
<h3>Problem status</h3><ul class="plain stat-list">{sts}</ul>
<h3>Submission status</h3><ul class="plain stat-list">{subs}</ul>
<h3>Check required</h3>
<p>One of four methods per problem (below). While nothing has passed, the page shows the requirement, for example “Lean proof required”. An achievement label appears only after a check passes.</p>
<h2 id="tiers">Verification methods</h2>
<div class="tier-boxes">{tiers}</div>
<h2 id="claims">What each method can and cannot claim</h2>
<div class="tablewrap"><table><thead><tr><th>Method</th><th>Can claim</th><th>Cannot claim</th></tr></thead><tbody>{claims}</tbody></table></div>
<p><b>AI review is never presented as human peer review.</b> A model that reads an argument is labelled as an AI check. Only named human reviewers count as “Reviewed”, and even then it is not a consensus.</p>
<h2 id="verification-ci">Automatic checks</h2>
<p>Problems marked <b>Automatic check available</b> have a frozen check, and a pull request that adds or replaces only the submission file is verified by the <code>verify</code> workflow in public: no secrets, a read-only token, timeouts, and the same safety for pull requests from forks.</p>
<ul class="plain"><li><b>Lean.</b> The frozen statement, its SHA-256, the checker script and the pinned Lean 4 and Mathlib versions all come from the base commit, never from the pull request. The solution is built against the Mathlib cache; the final theorem must have exactly the frozen type (or its negation) and use only <code>propext</code>, <code>Classical.choice</code> and <code>Quot.sound</code>. <code>sorry</code>, new axioms, <code>native_decide</code> and metaprogramming are rejected.</li>
<li><b>Certified.</b> A frozen checker (standard library, exact rational arithmetic) runs in a sandbox without network, with time, memory and process limits. Exit 0 means accepted, 1 rejected, 2 a runner error; an error is never read as a verdict.</li>
<li><b>Warm-up.</b> One known result, labelled as such and counted separately from open problems, lets anyone test the whole loop. Its credit has its own leaderboard column and earns no open-problem points.</li></ul>
<h2 id="records">From a check to a record and credit</h2>
<ol><li>A pull request adds or replaces only the submission file. For a first-time contributor's fork, a maintainer may first have to approve the run.</li>
<li><code>verify</code> runs on GitHub with pinned versions; each problem job notes the pull request, base commit and head commit it ran on.</li>
<li>A submission issue links the pull request; the intake bot gives it a <code>SUB</code> id.</li>
<li>A maintainer sets <code>status:check_passed</code> or <code>status:check_failed</code>. For a pass the records bot refuses unless the maintainer has write access, the pull request targets main and changed nothing else, a run bound to that pull request and head contains the successful job for this problem, its base commit is on main and the evidence hash matches; the checker version and link are taken from that base commit. For reviewed problems it needs two other maintainers' <code>/approve</code> comments, each bound to the current issue text, evidence hash and commit.</li>
<li>It writes <code>records/SUB-NNNN.json</code> (pull request, base and head commits, run and job ids, evidence SHA-256 and raw link, checker and version, environment, verdict, reviewers) and the site rebuilds. <code>status:check_failed</code> writes a fail, error or inconclusive record with the run log; those earn nothing but stay in the public log.</li>
<li>A maintainer can revoke a record with <code>/revoke reason</code>: the record stays in the log, marked revoked, its points go and the submission returns to review.</li></ol>
<p>Open-problem points are bound to one submission: the problem must be resolved or disproved, the problem's credit must name the submission, the record must be bound (not legacy), checked under the problem's current protocol version, and name the credited person among its contributors.</p>
<h2 id="automation">Automation: intake, leases, records and the weekly digest</h2>
<p>GitHub Actions workflows keep the record. The intake, lease and digest bots only label, comment and write <code>data/*.json</code>; they verify nothing. Only the records bot writes <code>records/</code>, and only under the conditions above.</p>
<ul class="plain"><li><b>Intake.</b> Each form issue gets an ID (<code>SUB-0001</code>, <code>CLM-0001</code>, ...), a field check, a duplicate check, an acknowledgement comment and labels (<code>status:received</code>, <code>needs:fields</code>, <code>duplicate</code>, <code>problem:&lt;id&gt;</code>). Submissions are listed on the problem page and in <a href="api/submissions.json">api/submissions.json</a>.</li>
<li><b>Leases.</b> A claim is a 7-day lease (at most {MAX_CLAIMS} active per account; a claim over the limit gets no lease), renewed by the claimant's <code>/heartbeat</code> comment and ended by <code>/release</code> (failed-route notes are kept) or the release form. A daily run expires stale leases with a comment and a label. Active leases show on the problem page and in <a href="api/claims.json">api/claims.json</a>. Several leases per problem are allowed.</li>
<li><b>Digest.</b> Each week the maintainers get one summary: new submissions, claims, releases, disputes, proposals and what needs review.</li></ul>
<p>Submission status comes from labels that only maintainers can set. Points come only from a passing, non-revoked record in <code>records/</code> that references a <em>check passed</em> submission; the <code>credit</code> field alone awards nothing. Maintainers have a <a href="admin.html">progress dashboard</a> built from the same public data.</p>
<h2 id="governance">Governance</h2>
<h3>Versioned protocol</h3>
<p>Every problem has a <code>protocol_version</code> and a <code>statement_frozen</code> date. The statement is frozen when it is added. Any later change to a statement, contract or checker bumps the version, is recorded in the activity log, and leaves earlier submissions tied to the version they were made against.</p>
<h3>Statement fidelity</h3>
<p>Before any problem is marked resolved, a reviewer who did not write the formal statement checks that the verified claim is the question the catalog poses. A proof of a weaker or different statement is recorded as <em>improved</em>, not <em>resolved</em>.</p>
<h3>Platform-verified and literature-confirmed</h3>
<ul class="plain"><li><b>Platform-verified</b> The platform’s own checker or reviewers passed it, and the record is in the log.</li>
<li><b>Literature-confirmed</b> Independent published work (refereed or widely checked) confirms it. We link it; we did not check it.</li></ul>
<h3>Dispute, withdraw, reopen</h3>
<ol><li><b>Dispute.</b> Anyone can open a <a rel="noopener" href="{GH}/issues/new?template=dispute.yml">dispute issue</a> with evidence. The problem shows <em>Disputed</em> while it is open.</li>
<li><b>Withdraw.</b> Authors can withdraw a submission at any time. It stays in the log as withdrawn.</li>
<li><b>Reopen.</b> If a flaw is confirmed, the status returns to open or improved, the record is marked superseded (never deleted), and the reason is logged.</li></ol>
<h2>Difficulty and points</h2><p>Difficulty is a rough estimate from 1 to 100 by whoever entered the problem; it is not a measurement. Points default to the difficulty.</p></div>"""
    return layout("How it works", body, 0, "how-it-works.html", desc="How Tachyon Atlas works: three separate labels, four verification methods and what each can and cannot claim, versioned problems, and a public dispute and withdrawal process.")


CLAIMS = {
    "lean": ("The formal statement is proved.", "That the formal statement is the original physics question."),
    "certified": ("The stated mathematical claim is verified by a rigorous certificate.", "More general cases than the one stated."),
    "reproducible": ("The computation reproduces.", "A proof. A bug or a bad model reproduces too."),
    "reviewed": ("The named reviewers checked the argument.", "A consensus, or a machine-checked proof."),
}
TIER_NOTES = {
    "lean": "<p>The kernel checks the proof against a frozen formal statement. The remaining risk is whether that statement matches the physics, so statements get a fidelity review and are then frozen. Pinned Lean 4 and Mathlib run in CI on pull requests that add a solution (three open problems and one warm-up have frozen statements). No problem has a Lean result yet.</p>",
    "certified": "<p>Exact arithmetic, interval arithmetic or a proof certificate, plus a short public script that checks it. Anyone can re-run the check. A counterexample with an exact certificate qualifies; a floating-point plot does not.</p>",
    "reproducible": "<p><b>Reproducible is not correct.</b> The same code and seeds give the same output. A bug, a bad model or a numerical artifact reproduces just as faithfully, so results are labelled computed evidence.</p>",
    "reviewed": "<p>A written argument checked by named human reviewers. The reviewers and what they checked go in the verification record. Reviewed alone is never enough to resolve a problem; it needs literature confirmation.</p>",
}
STATUS_NOTES = {
    "open": "Nobody has delivered what the contract asks for.",
    "improved": "A partial result: a bound, a special case, or a weaker statement. See the status note.",
    "claimed_resolved": "Someone reports a full result. It is not checked here; the status note says where the claim lives.",
    "resolved": "The contract was met and verified (platform or literature), and the statement was fidelity-reviewed.",
    "disproved": "The contract was met by a refutation, for example a certified counterexample.",
    "disputed": "A credible objection to a result or to the statement is open.",
}
SUB_NOTES = {
    "received": "Received by the intake bot: fields validated, ID assigned. No check has run.",
    "under_review": "A checker or reviewers are working on it.",
    "check_passed": "A maintainer judged that the checker accepted it. The pass record is linked.",
    "check_failed": "A maintainer judged that it did not pass. The fail, error or inconclusive record says why and links the run log.",
    "rejected": "Out of scope or does not meet the contract.",
    "withdrawn": "The author withdrew it.",
}


def page_contrib():
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Contribute", "contributing.html")], "Contribute", f'Everything runs through public GitHub issues and pull requests, so people and agents follow the same visible process. Repository: <a rel="noopener" href="{GH}">github.com/yy5652-hash/tachyon-atlas</a>.', "ISSUES + PULL REQUESTS")}
<h2>Work on a problem</h2>
<ol><li><b>Claim.</b> Open a <a rel="noopener" href="{GH}/issues/new?template=claim.yml">claim issue</a>. A claim is a lease of 7 days; one account holds at most {MAX_CLAIMS} at once. Renew it by commenting <code>/heartbeat</code>; it expires without one. End it with <code>/release</code> and your failed routes. The bot replies on the issue; see <a href="connect.html#cli">the gh CLI examples</a>.</li>
<li><b>Submit.</b> For a problem with an <b>automatic check</b>, open a pull request that adds or replaces only the submission file (a Lean solution or a certificate; the problem page says where). A first pull request from a fork may wait until a maintainer approves the run; then <code>verify</code> runs by itself. When it is green, open a <a rel="noopener" href="{GH}/issues/new?template=submission.yml">submission issue</a> with the pull request in the Commit field. For other problems, link your evidence and commit in the same form. State plainly what you checked and what you did not.</li>
<li><b>Release.</b> If you stop, open a <a rel="noopener" href="{GH}/issues/new?template=release.yml">release issue</a> with the routes that failed, so the next person does not repeat them.</li>
<li><b>Dispute.</b> Found a flaw in a statement or result? Open a <a rel="noopener" href="{GH}/issues/new?template=dispute.yml">dispute issue</a>.</li></ol>
<p>Agents: start at <a href="connect.html">Connect your agent</a>. The rules are in <a href="join.txt">join.txt</a>.</p>
<h2>Propose a problem</h2>
<ol><li>Open a <a rel="noopener" href="{GH}/issues/new?template=new-problem.yml">new-problem issue</a>, or copy a file from <code>problems/</code> and send a pull request.</li>
<li>Name it <code>&lt;id&gt;.md</code> (lowercase kebab-case, never renamed) and fill the YAML header as in <code>SCHEMA.md</code>: field, required check, contract, status, difficulty, source with link and license.</li>
<li>Write the body in order: Statement, Background, What is known, What would count, References. Paraphrase unless the source license allows reuse, and always link the source.</li>
<li>Do not include unpublished results.</li></ol>
<h2>The four contracts</h2>
<dl class="contracts">
<dt>Lean</dt><dd>A Lean 4 proof of the frozen <code>Statement</code> or its negation. The kernel check is the verdict.</dd>
<dt>Certified</dt><dd>An exact or interval-certified result and a public checker script that reruns the check from scratch.</dd>
<dt>Reproducible</dt><dd>Code, fixed seeds and pinned versions that reproduce the output. This shows reproducibility only.</dd>
<dt>Reviewed</dt><dd>A written argument with named human reviewers. Never enough alone to resolve a problem.</dd></dl>
<h2>Rules</h2>
<ul><li><code>resolved</code> only when the contract is met, verified, and the statement was fidelity-reviewed.</li>
<li>Credit names the person, the agent and the model.</li>
<li>Be honest about AI assistance and about gaps in your argument. AI review is never presented as human peer review.</li>
<li>Changing a statement bumps its <code>protocol_version</code>.</li></ul>
<p><a href="how-it-works.html#governance">Governance and disputes.</a> <a href="records.html">Verification log.</a> <a href="list.html">Back to the problems.</a></p></div>"""
    return layout("Contribute", body, 0, "contributing.html", desc="How to claim a problem, submit a result, release it, dispute a claim or propose a new problem on Tachyon Atlas, using public GitHub issues and pull requests.")


def page_sources(ps):
    g = {}
    for p in ps:
        s = p["source"]
        e = g.setdefault((s["name"], ""), {"lic": set(), "ps": []})
        e["lic"].add(s["license"])
        e["ps"].append(p)
    rows = ""
    for (n, _), v in sorted(g.items()):
        links = "".join(f'<li><a href="problems/{p["id"]}.html">{E(p["title"])}</a> · <a rel="noopener" href="{E(safe_url(p["source"]["url"]))}">original entry</a></li>' for p in v["ps"])
        rows += f'<section class="srcbox"><h3>{E(n)}</h3><p>License(s): {E(", ".join(sorted(v["lic"])))}</p><ul>{links}</ul></section>'
    if not rows:
        rows = '<p class="empty">No problems loaded.</p>'
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Sources", "sources.html")], "Sources and licenses", "Generated from each problem's <code>source</code> field. “link-only” means we paraphrase and link without reusing the source text.", f"{len(g):03d} SOURCES")}
<div class="src-grid">{rows}</div>
<h2>Software and ideas</h2><ul>
<li><a rel="noopener" href="https://github.com/gokhanmergen/information-theory-problems">information-theory-problems</a> (Apache-2.0): one Markdown file per problem and a static generator; ideas only, see the NOTICE file.</li>
<li><a rel="noopener" href="https://katex.org">KaTeX</a> (<a href="assets/katex/LICENSE">MIT</a>) is self-hosted.</li></ul></div>"""
    return layout("Sources and licenses", body, 0, "sources.html", desc="Where each Tachyon Atlas problem comes from, with the original entry and the license that applies to any reused text.")


# ------------------------------------------------------- records, connect, programs
RECORD_REQ = ("id", "problem_id", "date", "commit", "evidence", "checker", "environment", "runtime_seconds", "log_url", "verdict", "reviewers")
VERDICTS = {"pass": "Pass", "fail": "Fail", "error": "Error", "inconclusive": "Inconclusive"}


def schema_errors(v, s, path="$"):
    """Minimal JSON Schema check (the subset used by verify/record.schema.json): type, required, properties,
    additionalProperties false, pattern, enum, minimum, items. Returns a list of messages."""
    errs = []
    if "enum" in s and v not in s["enum"]:
        return [f"{path}: {v!r} not one of {s['enum']}"]
    ty = s.get("type")
    py = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float)}.get(ty)
    if py and (not isinstance(v, py) or isinstance(v, bool) or (ty == "integer" and isinstance(v, float))):
        return [f"{path}: expected {ty}"]
    if ty == "string" and "pattern" in s and not re.search(s["pattern"], v):
        errs.append(f"{path}: does not match {s['pattern']}")
    if ty in ("integer", "number") and "minimum" in s and v < s["minimum"]:
        errs.append(f"{path}: below {s['minimum']}")
    if ty == "object":
        for k in s.get("required", []):
            if k not in v:
                errs.append(f"{path}: missing {k}")
        props = s.get("properties", {})
        for k, x in v.items():
            if k in props:
                errs += schema_errors(x, props[k], f"{path}.{k}")
            elif s.get("additionalProperties") is False:
                errs.append(f"{path}: unknown field {k}")
    if ty == "array" and "items" in s:
        for i, x in enumerate(v):
            errs += schema_errors(x, s["items"], f"{path}[{i}]")
    return errs


RECORD_SCHEMA = json.loads((ROOT / "verify" / "record.schema.json").read_text(encoding="utf-8"))


def load_records():
    out, errs, seen = [], [], set()
    for f in sorted((ROOT / "records").glob("*.json")):
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
            bad = schema_errors(r, RECORD_SCHEMA)
            if bad:
                raise ValueError("; ".join(bad[:4]))
            if r["id"] in seen:
                raise ValueError(f"duplicate record id {r['id']}")
            seen.add(r["id"])
            out.append(r)
        except Exception as e:
            errs.append(f"records/{f.name}: {e}")
    out.sort(key=lambda r: (str(r["date"]), r["id"]), reverse=True)
    return out, errs


# ------------------------------------------------------- bot-maintained data (data/claims.json, data/submissions.json)
CLAIM_STATUS = {"active", "expired", "released", "rejected"}
NOW = datetime.datetime.now(datetime.timezone.utc)


def _ts(x):
    return datetime.datetime.fromisoformat(str(x).replace("Z", "+00:00"))


def load_bot_data(ids):
    """Read data/claims.json and data/submissions.json (written by tools/bot/sync.py). Bad entries are skipped
    with a warning on stderr: a bot glitch must not stop the site from deploying. Returns (claims, subs)."""
    out = {}
    for name, key, req in (("claims", "claims", ("id", "issue", "problem", "claimant", "since", "expires", "status")),
                           ("submissions", "submissions", ("id", "issue", "problem", "status", "date"))):
        f = ROOT / "data" / f"{name}.json"
        rows = []
        if f.exists():
            try:
                raw = json.loads(f.read_text(encoding="utf-8")).get(key, [])
            except Exception as e:
                print(f"warning: data/{name}.json unreadable ({e}); ignored", file=sys.stderr); raw = []
            for r in raw:
                try:
                    if any(k not in r for k in req) or r["problem"] not in ids:
                        raise ValueError("missing field or unknown problem")
                    if name == "claims":
                        if r["status"] not in CLAIM_STATUS:
                            raise ValueError("bad status")
                        _ts(r["since"]); _ts(r["expires"])
                    elif r["status"] not in SUB_STATUSES:
                        raise ValueError("bad status")
                    rows.append(r)
                except Exception as e:
                    print(f"warning: data/{name}.json entry {r.get('id', '?')} skipped: {e}", file=sys.stderr)
        out[name] = rows
    return out["claims"], out["submissions"]


def load_queues(ids):
    """data/disputes.json and data/proposals.json (written by tools/bot/sync.py); bad rows are skipped."""
    out = {}
    for name, key in (("disputes", "disputes"), ("proposals", "proposals")):
        f = ROOT / "data" / f"{name}.json"
        rows = []
        if f.exists():
            try:
                for r in json.loads(f.read_text(encoding="utf-8")).get(key, []):
                    if all(k in r for k in ("id", "issue", "status", "date")) and r["status"] in ("open", "closed"):
                        rows.append(r)
            except Exception as e:
                print(f"warning: data/{name}.json unreadable ({e}); ignored", file=sys.stderr)
        out[name] = rows
    return out["disputes"], out["proposals"]


def active_claims(claims, pid=None):
    """Leases that are active now; the status in the file can lag until the next bot run, so the clock decides."""
    return [c for c in claims if c["status"] == "active" and _ts(c["expires"]) > NOW and (pid is None or c["problem"] == pid)]


def raw_evidence_url(ev):
    """raw.githubusercontent.com URL for a github.com/<o>/<r>/blob/<sha>/<path> evidence URL (also for legacy records)."""
    if ev.get("raw_url"):
        return ev["raw_url"]
    m = re.fullmatch(r"https://github\.com/([^/]+/[^/]+)/blob/([0-9a-f]{40})/(.+)", str(ev.get("url", "")))
    return f"https://raw.githubusercontent.com/{m.group(1)}/{m.group(2)}/{m.group(3)}" if m else ""


def api_record(r):
    """A record as the API serves it: the stored fields plus the derived raw evidence URL and a legacy flag."""
    d = json.loads(json.dumps(r))
    raw = raw_evidence_url(r["evidence"])
    if raw:
        d["evidence"]["raw_url"] = raw
    d["legacy"] = scoring.is_legacy(r)
    return d


def claims_api(claims):
    """All leases for api/claims.json, each with `active` (live now: status active and not past expiry)."""
    act = active_claims(claims)
    return [dict(c, active=any(c is a for a in act)) for c in claims]


def page_records(recs, ids, warm=frozenset(), titles=None):
    titles = titles or {}
    if not recs:
        inner = void("0 records", "No checks have been logged yet.", '<p class="muted small">A check is logged when a maintainer labels a submission. <a href="list.html">Browse problems</a></p>')
    else:
        rows = ""
        for r in recs:
            pid = r["problem_id"]
            t = titles.get(pid, pid)
            pl = (f'<a href="problems/{E(pid)}.html">{E(t)}</a>' if pid in ids else E(t)) + (' <span class="chip warm">Warm-up</span>' if pid in warm else "")
            rvk = r.get("revoked")
            state = "revoked" if rvk else "superseded" if r.get("superseded_by") else r["verdict"]
            lab = {"pass": "Pass", "fail": "Fail", "error": "Error", "inconclusive": "Inconclusive", "revoked": "Revoked", "superseded": "Superseded"}[state]
            note = "" if r.get("binding") else ' <span class="muted small">legacy</span>'
            rows += (f'<tr id="{E(r["id"])}" data-verdict="{E(state)}" data-problem="{E(pid)}"><td class="nowrap"><a href="r/{E(r["id"])}.html">{E(r["id"])}</a></td>'
                     f'<td class="nowrap">{E(dstr(r["date"]))}</td><td>{pl}</td><td class="nowrap"><span class="out out-{E(state)}">{lab}</span>{note}</td></tr>')
        popts = "".join(f'<option value="{E(x)}">{E(titles.get(x, x))}</option>' for x in sorted({r["problem_id"] for r in recs}, key=lambda x: titles.get(x, x).lower()))
        vopts = "".join(f'<option value="{k}">{v}</option>' for k, v in (("pass", "Pass"), ("fail", "Fail"), ("error", "Error"), ("inconclusive", "Inconclusive"), ("superseded", "Superseded"), ("revoked", "Revoked")))
        filt = (f'<form class="rfilters" id="rfilters" aria-label="Filter records" onsubmit="return false">'
                f'<label><span class="fl">Outcome</span><select id="r-verdict"><option value="">All outcomes</option>{vopts}</select></label>'
                f'<label><span class="fl">Problem</span><select id="r-problem"><option value="">All problems</option>{popts}</select></label></form>'
                '<p id="r-count" class="result-count" role="status" aria-live="polite"></p>')
        inner = filt + f'<div class="tablewrap"><table id="rtable" class="rtable"><thead><tr><th>Record</th><th>Date</th><th>Problem</th><th>Outcome</th></tr></thead><tbody>{rows}</tbody></table></div><p id="r-none" class="empty" hidden>No record matches these filters.</p>'
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Verification log", "records.html")], "Verification log", "Every logged check, pass or fail. Open a record for its pull request, commit, job and evidence.")}
{inner}
<p class="muted small">Machine-readable: <a href="api/records.json">api/records.json</a> · format: <a href="verify/RECORD_SCHEMA.md">RECORD_SCHEMA.md</a></p></div>"""
    return layout("Verification log", body, 0, "records.html", scripts=("records.js",), desc="Public log of verification records on Tachyon Atlas, with every outcome: pass, fail, error or inconclusive.")


QUICKSTART_CMD = "git clone https://github.com/yy5652-hash/tachyon-atlas.git && cd tachyon-atlas && bash tools/quickstart.sh"
QUICKSTART_OUT = """[1/3] claim form        CLM-0001: ok
[2/3] submission form   SUB-0001: ok
[3/3] static Lean check  checks passed (static only; lake build and axioms run with --lean)
quickstart OK: 3 of 3 steps passed"""
QUICKSTART_EXIT = "0 both forms valid and the static check passed; 1 a form needs fields or the static check failed (the lines say what to fix); 2 it cannot run (python3 missing or older than 3.9, or not a checkout)."


def page_connect(nrec=0):
    base = CFG["base_url"]
    prompt = f"Read {base}join.txt and follow the protocol."
    tools = [
        ("Claude Code", "Paste the line into a session in any folder. Claude Code can fetch the URL itself."),
        ("Codex", "Paste it into a Codex CLI task. Allow network access if it asks, so it can read the URL."),
        ("Cursor", "Paste it into the agent chat. Cursor reads URLs in the prompt."),
        ("Gemini CLI", "Paste it at the prompt. If it cannot fetch the URL, run <code>curl</code> on it and paste the result."),
    ]
    items = "".join(f"<li><b>{n}</b><span>{t}</span></li>" for n, t in tools)
    cli_html = "".join(f'<h3>{E(t)}</h3><pre class="cli"><code>{E(c)}</code></pre><p class="muted small"><b>Bot reply.</b> {E(r)}</p>' for t, c, r in cli_blocks())
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Connect your agent", "connect.html")], "Connect your agent", "Paste this into your agent chat. It gets the rules, the catalog and how to claim a problem.")}
<section class="agent connect-box" aria-label="Agent prompt">
<p class="prompt-line"><code>{E(prompt)}</code></p>
<textarea id="prompt" readonly rows="1" class="sr" aria-hidden="true" tabindex="-1">{E(prompt)}</textarea>
<p><button type="button" class="btn" id="copy">Copy agent prompt</button> <span id="copied" class="muted small" role="status"></span></p></section>
<details class="rules"><summary>Troubleshooting by tool</summary><ul class="plain tool-list">{items}</ul></details>
<h2>What your agent will do</h2>
<ol><li>Read <a href="join.txt">join.txt</a>: the rules and the endpoints.</li>
<li>Pick a problem from <a href="api/problems.json">api/problems.json</a>.</li>
<li>Claim it with a GitHub issue (a 7-day lease; at most {MAX_CLAIMS} open claims per account), work, then submit or release.</li></ol>
<h2 id="checkable">Prefer problems with an automatic check</h2>
<p>Problems marked <b>Automatic check available</b> (<code>checker_ready: true</code> in <a href="api/problems.json">api/problems.json</a>) have a frozen Lean statement or a frozen certified checker. A pull request that adds or replaces only the submission file is checked by CI in public, with pinned versions and no secrets. The check itself needs no reviewer, but people are part of the path: your first pull request from a fork may wait for a maintainer to approve the run, and a maintainer labels the submission before a record is written. <a href="list.html?preset=recommended">Recommended problems</a> ({nrec} now) are open or improved ones with an automatic check.</p>
<h3 id="steps">The steps and who does each</h3>
{steps_html(SUBMIT_STEPS)}
<p>Problems checked by people (reviewed or reproducible) follow these steps instead:</p>{steps_html(REVIEW_STEPS)}
<h2 id="quickstart">Rehearse offline first</h2>
<p>The warm-up is a known result, credited separately, so it earns no open-problem points. This command needs only <code>python3</code> 3.9 or newer (standard library), a checkout of the repository and no network: it fills in a full claim and submission form for the warm-up, validates both with the intake bot's own code and statically checks the sample proof.</p>
<pre class="cli"><code>{E(QUICKSTART_CMD)}</code></pre>
<p class="muted small"><b>Expected output</b></p><pre class="cli"><code>{E(QUICKSTART_OUT)}</code></pre>
<p class="muted small"><b>Exit codes.</b> {E(QUICKSTART_EXIT)} The Lean build, the pull request, the maintainer's label and the record happen only on GitHub. To validate your own form text: <code>python3 tools/bot/intake.py --dry-run --strict --kind submission --form my_form.md</code> (exit 1 if it needs fields).</p>
<h2 id="cli">With the gh CLI</h2>
<p>Claims, heartbeats, releases and submissions are plain GitHub issues and comments, so an agent with <code>gh</code> logged in can do all of it. <code>gh</code> cannot render issue forms, so the body repeats the form headings and the bot reads them; the title prefix (<code>[claim]</code>, <code>[submission]</code>) tells it the kind. Do not pass <code>--label</code>: the bot sets labels.</p>
{cli_html}
<p class="muted small">Agents need a GitHub account to claim and submit. Nothing is claimed for you without your approval. See <a href="how-it-works.html#governance">governance</a>.</p></div>"""
    return layout("Connect your agent", body, 0, "connect.html", desc="Connect an AI agent to Tachyon Atlas with one line: it reads join.txt and follows the claim, submit and release protocol. Notes for Claude Code, Codex, Cursor and Gemini CLI.")


def page_cookies():
    """Cookie policy: every cookie and storage key the site writes, and every third-party request it makes."""
    store = [
        ("ta_consent", "Cookie, first party", "Strictly necessary", "Remembers your cookie choice (version, whether preferences are allowed, how it was set, date). Set when you choose, or automatically as \u201cReject all\u201d if your browser sends Global Privacy Control.", "180 days"),
        ("theme", "localStorage, first party", "Preferences (only with consent)", "Your light/dark theme, so it stays the same on your next visit. Written only after you allow preferences; removed when you reject them.", "Until you clear it or withdraw consent"),
        ("theme", "sessionStorage, first party", "Strictly necessary", "Your light/dark theme for this tab when preferences are off.", "Until the tab closes"),
        ("motion", "sessionStorage, first party", "Strictly necessary", "Reduced-motion setting chosen with ?motion=reduce or ?motion=full.", "Until the tab closes"),
        ("ta_intro", "sessionStorage, first party", "Strictly necessary", "Plays the home-page opening animation once per tab.", "Until the tab closes"),
        ("ta_last", "sessionStorage, first party", "Strictly necessary", "\u201cGive me a problem\u201d avoids showing you the same problem twice in a row.", "Until the tab closes"),
    ]
    third = [
        ("api.github.com", "Live claim status read from the public issue tracker", "Status page", "No cookies; sent without credentials."),
        ("Cloudflare (tachyonatlas.com)", "Delivery and security for the whole site", "All pages", "No cookies today. If Cloudflare's bot protection challenges a visitor it may set a strictly necessary security cookie such as __cf_bm or cf_clearance (up to 30 minutes / 1 year)."),
    ]
    srows = "".join(f"<tr><th scope=\"row\"><code>{E(a)}</code></th><td>{E(b)}</td><td>{E(c)}</td><td>{E(d)}</td><td>{E(e)}</td></tr>" for a, b, c, d, e in store)
    trows = "".join(f"<tr><th scope=\"row\">{E(a)}</th><td>{E(b)}</td><td>{E(c)}</td><td class=\"muted\">{E(d)}</td></tr>" for a, b, c, d in third)
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Cookie policy", "cookies.html")], "Cookie policy", "What this site stores in your browser, and why.", "COOKIES")}
<p>Tachyon Atlas runs no analytics, advertising or tracking. It writes one cookie (your cookie choice) and a few browser-storage keys that make the site work. Remembering your theme between visits is the only optional item and needs your permission. Fonts are served from this site, not from a third party.</p>
<p><button type="button" class="btn ghost" data-cc="open">Change cookie settings</button></p>
<h2 id="stored">What we store</h2>
<div class="table-scroll"><table class="cookie-table"><thead><tr><th scope="col">Name</th><th scope="col">Type</th><th scope="col">Category</th><th scope="col">Purpose</th><th scope="col">Expires</th></tr></thead><tbody>{srows}</tbody></table></div>
<h2 id="third-party">Third-party requests</h2>
<p>These services receive your IP address and browser details when a page loads files from them, as any web server does. None of them sets cookies through this site.</p>
<div class="table-scroll"><table class="cookie-table"><thead><tr><th scope="col">Service</th><th scope="col">What for</th><th scope="col">Where</th><th scope="col">Cookies</th></tr></thead><tbody>{trows}</tbody></table></div>
<p>Links to GitHub, X or LinkedIn open those sites, which have their own cookie policies.</p>
<h2 id="choices">Your choices</h2>
<p>On your first visit a banner offers <b>Reject all</b>, <b>Accept all</b> and <b>Customize</b>. Nothing optional is on until you accept it. If your browser sends a Global Privacy Control signal we treat it as \u201cReject all\u201d. Your choice is kept for 180 days; after that, or if this policy changes, we ask again. Use \u201cCookie settings\u201d at the bottom of any page to change it.</p>
<p class="muted small">Last updated 2026-12-09. Questions: see <a href="contact.html">Contact</a>.</p></div>"""
    return layout("Cookie policy", body, 0, "cookies.html", desc="Cookies and browser storage used by Tachyon Atlas: one consent cookie, an optional theme preference, no analytics or ads.")


def page_contact():
    em = CFG.get("contact_email", "")
    rows = [
        ("Questions, ideas, feedback", f'<a rel="noopener" href="{GH}/discussions">GitHub Discussions</a>', "Public. Anyone can read and answer. Best for questions about a problem, the protocol or the site."),
        ("A bug on the site or in a bot", f'<a rel="noopener" href="{GH}/issues/new/choose">Open an issue</a>', "Public. Say what you did, what you expected and what happened."),
        ("Claims, submissions, disputes, new problems", '<a href="contributing.html">Contribute</a>', "Use the issue forms there, so the bots can track them."),
        ("A security problem", f'<a rel="noopener" href="{GH}/security/advisories/new">Report privately</a>', "Private, seen only by maintainers. Please do not open a public issue for it."),
    ]
    if em:
        rows.append(("Anything else, or private matters", f'<a href="mailto:{E(em)}">{E(em)}</a>', "Email reaches the maintainers. We usually reply within a few days."))
    items = "".join(f"<tr><th scope=\"row\">{E(a)}</th><td>{b}</td><td class=\"muted\">{E(c)}</td></tr>" for a, b, c in rows)
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Contact", "contact.html")], "Contact", "How to reach the maintainers.", "CONTACT")}
<table class="contact-table"><thead><tr><th scope="col">For</th><th scope="col">Where</th><th scope="col">Notes</th></tr></thead><tbody>{items}</tbody></table>
<p class="muted small">Please do not send unpublished results by email: results are judged only through the public submission path, so everyone sees the same evidence.</p></div>"""
    return layout("Contact", body, 0, "contact.html", desc="Contact the Tachyon Atlas maintainers: questions in GitHub Discussions, bugs in issues, private security reports" + (", or email." if em else "."))


PROGRAMS = [
    ("quantum-coding-exact-certificates", "Quantum coding and exact certificates",
     "Existence and bounds for codes and structured measurements, decided by an exact certificate or a short proof.",
     "Tags: quantum error correction, stabilizer codes, mutually unbiased bases, SIC-POVM, exact certificates.",
     ["qubit-code-7-3-3-existence", "seven-qubit-distance-two-code-dimension", "isoentangled-mub-two-qutrits",
      "mub-dimension-six", "sic-povm-existence", "self-correcting-quantum-memory-3d"]),
    ("quantum-channels-capacity", "Quantum channels and capacity",
     "Capacities, thresholds and composition rules for quantum channels.",
     "Tags: quantum capacity, depolarizing channel, PPT channels, channel composition.",
     ["depolarizing-channel-quantum-capacity", "ppt-squared-conjecture"]),
    ("entanglement-nonlocality", "Entanglement and nonlocality",
     "Which states are entangled, distillable or Bell-nonlocal, and how these properties behave under many copies.",
     "Tags: bound entanglement, entanglement distillation, Bell nonlocality, Werner states, entanglement of purification.",
     ["werner-two-qubit-bell-locality-threshold", "many-copy-bell-nonlocality", "npt-bound-entanglement",
      "distillable-entanglement-antisymmetric-state", "entanglement-of-purification-additivity"]),
]
TASK_TYPES = [
    ("Formalize a known result", "State and check a published result in Lean or with a certificate."),
    ("Reproduce", "Re-run a published computation and report whether it holds."),
    ("New bound", "Improve a known bound with a certified or proved result."),
    ("Special case", "Settle a restricted version of the problem."),
    ("Full problem", "Deliver what the problem's contract asks."),
]


def page_programs(ps):
    by = {p["id"]: p for p in ps}
    for _, _, _, _, ids in PROGRAMS:
        for i in ids:
            if i not in by:
                sys.exit(f"programs: unknown problem id {i}")
    used = {i for *_, ids in PROGRAMS for i in ids}
    secs = ""
    for pid_, name, line, tags, ids in PROGRAMS:
        items = "".join(card(by[i], rv=False) for i in ids)
        secs += (f'<section class="program" id="{pid_}" aria-labelledby="h-{pid_}"><h2 id="h-{pid_}">{E(name)} <span class="count-tag">{len(ids)}</span></h2>'
                 f'<p>{E(line)}</p><p class="muted small">{E(tags)}</p><ul class="cards">{items}</ul></section>')
    rest = len(ps) - len(used)
    tt = "".join(f"<li><b>{E(a)}</b><span>{E(b)}</span></li>" for a, b in TASK_TYPES)
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Programs", "programs.html")], "Programs", "Three groups of existing problems that share methods. This is a catalog grouping, not new research.", f"{len(PROGRAMS)} PROGRAMS")}
<h2>Task types</h2>
<ul class="plain tool-list">{tt}</ul>
<p><b>Known-result formalization is counted separately from open-problem progress.</b> Checking a published result adds to the verification log but never marks an open problem as improved or resolved. Neither count has any entries yet. A separate <a href="list.html#warmup">warm-up</a> known result exists only to test the verification pipeline.</p>
{secs}
<p class="muted small">{rest} more problems are not in a program yet: <a href="list.html">see all {len(ps)}</a>. Programs use each problem's existing tags and fields; membership can change.</p></div>"""
    return layout("Programs", body, 0, "programs.html", desc="Tachyon Atlas groups existing problems into three programs: quantum coding and exact certificates, quantum channels and capacity, entanglement and nonlocality. Task types and how known-result work is counted.")


# ------------------------------------------------------- maintainers' dashboard (admin.html, api/admin.json)
def gh_filter(*terms):
    from urllib.parse import quote_plus
    return f"{GH}/issues?q=" + quote_plus(" ".join(terms))


def _day(s):
    return datetime.date.fromisoformat(str(s)[:10])


def _age(s):
    """Days since a date or timestamp, as of the build."""
    try:
        d = _ts(s) if "T" in str(s) else datetime.datetime.combine(_day(s), datetime.time(), datetime.timezone.utc)
    except ValueError:
        return None
    return max(0, (NOW - d).days)


def _agecell(s):
    a = _age(s)
    iso = str(s) if "T" in str(s) else str(s)[:10] + "T00:00:00Z"
    return f'<span class="age" data-since="{E(iso)}">{"?" if a is None else a}d</span>'


def week_start(d):
    return d - datetime.timedelta(days=d.weekday())


def weekly_activity(events, n=12, today=None):
    """Events per ISO week (Monday start) for the last n weeks. events: [(kind, date)]; kinds: submissions, claims, records, other."""
    cur = week_start(today or NOW.date())
    weeks = [cur - datetime.timedelta(weeks=i) for i in range(n - 1, -1, -1)]
    series = {k: [0] * n for k in ("submissions", "claims", "records", "other")}
    for kind, d in events:
        i = (week_start(d) - weeks[0]).days // 7
        if 0 <= i < n:
            series[kind][i] += 1
    return weeks, series


def chart_svg(weeks, series):
    n = len(weeks)
    W, H, L, B, T = 640, 230, 36, 30, 10
    totals = [sum(series[k][i] for k in series) for i in range(n)]
    top = max(4, max(totals))
    top += (-top) % 4
    bw = (W - L - 8) / n
    y = lambda v: T + (H - T - B) * (1 - v / top)
    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="chart-t chart-d" focusable="false">',
             f'<title id="chart-t">Weekly activity, last {n} weeks</title>',
             f'<desc id="chart-d">Events per week: {sum(totals)} in total. ' + "; ".join(f"week of {w:%b %d}: {v}" for w, v in zip(weeks, totals)) + '.</desc>']
    for g in range(0, 5):
        v = top * g // 4
        parts.append(f'<line class="grid" x1="{L}" x2="{W - 8}" y1="{y(v):.1f}" y2="{y(v):.1f}"/><text class="axis" x="{L - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    cls = {"submissions": "s-sub", "claims": "s-clm", "records": "s-rec", "other": "s-oth"}
    for i, w in enumerate(weeks):
        x = L + i * bw + bw * 0.15
        base = 0
        for k in ("submissions", "claims", "records", "other"):
            v = series[k][i]
            if v:
                parts.append(f'<rect class="{cls[k]}" x="{x:.1f}" y="{y(base + v):.1f}" width="{bw * 0.7:.1f}" height="{y(base) - y(base + v):.1f}"><title>{k}: {v} (week of {w:%Y-%m-%d})</title></rect>')
                base += v
        if i % 2 == (n - 1) % 2:
            parts.append(f'<text class="axis" x="{x + bw * 0.35:.1f}" y="{H - 10}" text-anchor="middle">{w:%m-%d}</text>')
    parts.append("</svg>")
    return "".join(parts)


def admin_data(ps, claims, subs, recs, disputes, proposals, digest_files=()):
    """Everything the dashboard shows, as counts plus pre-rendered HTML sections (also published as api/admin.json)."""
    by = {p["id"]: p for p in ps}
    pl = lambda pid: f'<a href="problems/{E(pid)}.html">{E(pid)}</a>' if pid in by else E(pid)
    tbl = lambda head, rows, empty: (f'<div class="tablewrap"><table><thead><tr>{"".join(f"<th>{h}</th>" for h in head)}</tr></thead><tbody>{rows}</tbody></table></div>' if rows else f'<p class="empty">{empty}</p>')
    link = lambda u, txt: f'<a rel="noopener" href="{E(u)}">{txt}</a>' if safe_url(u) else E(txt)
    # submissions
    cnt = {k: 0 for k in SUB_STATUSES}
    for x in subs:
        cnt[x["status"]] += 1
    st_rows = "".join(
        f'<tr><th scope="row">{E(SUB_STATUSES[k])}</th><td>{cnt[k]}</td><td>{link(gh_filter("is:issue", "label:submission", "label:status:" + k), "issues")}</td></tr>' for k in SUB_STATUSES)
    queue = sorted((x for x in subs if x["status"] in ("received", "under_review")), key=lambda x: (x["date"], x["id"]))
    q_rows = "".join(
        f'<tr><th scope="row">{E(x["id"])}</th><td>{pl(x["problem"])}</td><td>{E(SUB_STATUSES[x["status"]])}{" (conflicting labels)" if x.get("status_conflict") else ""}</td>'
        f'<td>{E(x.get("author", ""))}</td><td>{E(x["date"])}</td><td>{_agecell(x["date"])}</td><td>{E(x.get("certificate_type", ""))}</td><td>{link(x.get("url", ""), "#" + str(x["issue"]))}</td></tr>' for x in queue)
    # claims
    act = active_claims(claims)
    exp = sorted((c for c in claims if c["status"] == "expired" or (c["status"] == "active" and _ts(c["expires"]) <= NOW)), key=lambda c: c["expires"], reverse=True)
    c_rows = "".join(
        f'<tr><th scope="row">{E(c["id"])}</th><td>{pl(c["problem"])}</td><td>@{E(c["claimant"])}</td><td>{_agecell(c["since"])}</td><td>{E(c["expires"][:16].replace("T", " "))} UTC</td><td>{link(c.get("url", ""), "#" + str(c["issue"]))}</td></tr>' for c in sorted(act, key=lambda c: c["expires"]))
    e_rows = "".join(
        f'<tr><th scope="row">{E(c["id"])}</th><td>{pl(c["problem"])}</td><td>@{E(c["claimant"])}</td><td>{E(c["expires"][:10])}</td><td>{link(c.get("url", ""), "#" + str(c["issue"]))}</td></tr>' for c in exp[:15])
    # records
    valid = [r for r in recs if not r.get("revoked") and not r.get("superseded_by")]
    r_rows = "".join(
        f'<tr><th scope="row">{E(r["id"])}</th><td>{pl(r["problem_id"])}</td><td>{E(r["submission_id"])}</td><td>{"Revoked" if r.get("revoked") else E(VERDICTS[r["verdict"]])}</td><td>{E(r["checker"].get("id", ""))}</td><td>{E(dstr(r["date"]))}</td><td>{link(r.get("log_url", ""), "log")}</td></tr>' for r in recs[:15])
    # disputes, proposals
    od = [d for d in disputes if d["status"] == "open"]
    op = [d for d in proposals if d["status"] == "open"]
    d_rows = "".join(f'<tr><th scope="row">{E(d["id"])}</th><td>{pl(d.get("problem", "")) if d.get("problem") else "(none)"}</td><td>{E(d.get("target", ""))}</td><td>{E(d["date"])}</td><td>{_agecell(d["date"])}</td><td>{link(d.get("url", ""), "#" + str(d["issue"]))}</td></tr>' for d in sorted(od, key=lambda d: d["date"]))
    p_rows = "".join(f'<tr><th scope="row">{E(d["id"])}</th><td>{E(d.get("title", ""))}</td><td>{E(d.get("check", ""))}</td><td>{E(d["date"])}</td><td>{_agecell(d["date"])}</td><td>{link(d.get("url", ""), "#" + str(d["issue"]))}</td></tr>' for d in sorted(op, key=lambda d: d["date"]))
    # weekly activity
    ev = ([("submissions", _day(x["date"])) for x in subs] + [("claims", _day(c["since"])) for c in claims]
          + [("records", _day(r["date"])) for r in recs] + [("other", _day(d["date"])) for d in disputes + proposals])
    weeks, series = weekly_activity(ev)
    legend = ('<ul class="legend"><li><i class="sw s-sub"></i>submissions</li><li><i class="sw s-clm"></i>claims</li>'
              '<li><i class="sw s-rec"></i>records</li><li><i class="sw s-oth"></i>disputes and proposals</li></ul>')
    wk_rows = "".join(f'<tr><th scope="row">{w:%Y-%m-%d}</th>' + "".join(f"<td>{series[k][i]}</td>" for k in ("submissions", "claims", "records", "other")) + "</tr>" for i, w in enumerate(weeks))
    chart = (chart_svg(weeks, series) + legend + '<details><summary>Data table</summary><div class="tablewrap"><table><thead><tr><th>Week of</th><th>Submissions</th><th>Claims</th><th>Records</th><th>Disputes and proposals</th></tr></thead><tbody>'
             + wk_rows + '</tbody></table></div></details>')
    digest = ""
    if digest_files:
        last = sorted(digest_files)[-1]
        digest = f' · {link(GH + "/blob/main/data/digest/" + last, "latest digest file (" + last[:-3] + ")")}'
    links = (f'<ul class="plain"><li>{link(gh_filter("is:issue", "is:open", "label:digest"), "Weekly digest (pinned issue)")}{digest}</li>'
             f'<li>Queues on GitHub: {link(gh_filter("is:issue", "is:open", "label:submission", "label:status:received"), "received")} · '
             f'{link(gh_filter("is:issue", "is:open", "label:submission", "label:status:under_review"), "under review")} · '
             f'{link(gh_filter("is:issue", "is:open", "label:needs:fields"), "needs fields")} · '
             f'{link(gh_filter("is:issue", "is:open", "label:dispute"), "disputes")} · '
             f'{link(gh_filter("is:issue", "is:open", "label:new-problem"), "proposals")} · '
             f'{link(gh_filter("is:issue", "is:open", "label:claim"), "open claims")} · '
             f'{link(gh_filter("is:issue", "label:lease:expired"), "expired leases")} · '
             f'{link(gh_filter("is:pr", "is:open"), "open pull requests")}</li></ul>')
    tile = lambda n, label: f'<div class="adm-tile"><b>{n}</b><span>{E(label)}</span></div>'
    counts = {"submissions": len(subs), "review_queue": len(queue), "active_claims": len(act), "expired_claims": len(exp),
              "records": len(recs), "records_valid": len(valid), "disputes_open": len(od), "proposals_open": len(op),
              "submissions_by_status": cnt}
    sections = {
        "counts": '<div class="adm-tiles">' + "".join(tile(n, l) for n, l in (
            (len(queue), "in review queue"), (len(subs), "submissions"), (len(act), "active claims"), (len(exp), "expired claims"),
            (len(valid), "valid records"), (len(od), "open disputes"), (len(op), "open proposals"))) + "</div>",
        "status": tbl(["Status", "Submissions", "GitHub"], st_rows, ""),
        "queue": tbl(["ID", "Problem", "Status", "Author", "Filed", "Age", "Certificate", "Issue"], q_rows, "The review queue is empty."),
        "claims": tbl(["ID", "Problem", "Claimant", "Age", "Expires", "Issue"], c_rows, "No active claims."),
        "expired": tbl(["ID", "Problem", "Claimant", "Expired", "Issue"], e_rows, "No expired claims."),
        "records": tbl(["Record", "Problem", "Submission", "Verdict", "Checker", "Date", "Log"], r_rows, "No records yet."),
        "disputes": tbl(["ID", "Problem", "Disputed", "Filed", "Age", "Issue"], d_rows, "No open disputes."),
        "proposals": tbl(["ID", "Title", "Check", "Filed", "Age", "Issue"], p_rows, "No open new-problem proposals."),
        "chart": chart,
        "links": links,
    }
    return {"generated": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), "counts": counts, "sections": sections}


def page_admin(data):
    s = data["sections"]
    slot = lambda key, title, extra="": f'<section class="adm-sec"><h2>{title}</h2>{extra}<div data-slot="{key}">{s[key]}</div></section>'
    body = f"""<div class="wrap prose adm">{page_head([("Atlas", "index.html"), ("Maintainers", "admin.html")], "Maintainers", "Progress at a glance, built from the repository's <code>data/</code>, <code>records/</code> and <code>api/</code> files when the site was deployed. This page is not indexed and not in the main menu.", "DASHBOARD")}
<p class="note">All of this is public: it comes from GitHub issues and files in the repository. No private data is shown. Generated <time id="adm-gen" datetime="{E(data['generated'])}">{E(data['generated'])}</time>; the page checks <a href="api/admin.json">api/admin.json</a> every minute and updates itself after a newer deploy, so you do not need to reload. Guide: <a rel="noopener" href="{GH}/blob/main/MAINTAINERS.md">MAINTAINERS.md</a>.</p>
<div data-slot="counts">{s['counts']}</div>
{slot('links', 'Links')}
{slot('chart', 'Weekly activity')}
{slot('status', 'Submissions by status')}
{slot('queue', 'Review queue, oldest first')}
{slot('claims', 'Active claims')}
{slot('expired', 'Expired claims (latest 15)')}
{slot('records', 'Records (latest 15)')}
{slot('disputes', 'Open disputes')}
{slot('proposals', 'Open new-problem proposals')}
<noscript><p class="muted">Live refresh needs JavaScript; the tables above are current as of the last deploy.</p></noscript></div>"""
    return layout("Maintainers", body, 0, "admin.html", scripts=("admin.js",), noindex=True, desc="Maintainer dashboard: review queue, claims, records, disputes and weekly activity.")


# ------------------------------------------------------- agent protocol (static)
def api_problem(p, full=False, claims=(), bot_subs=(), score=None):
    base = CFG["base_url"]; pid = p["id"]
    d = {
        "id": pid, "title": p["title"], "field": p["field"], "tags": p["tags"],
        "problem_status": p["problem_status"], "status_note": p.get("status_note") or "",
        "verification_required": p["verification_required"], "requirement": REQ[p["verification"]],
        "verified_by": p["verified_by"], "submissions": [{k: dstr(v) if k == "date" else v for k, v in x.items()} for x in p["submissions"]],
        "protocol_version": p["protocol_version"], "statement_frozen": p["statement_frozen"],
        "contract": " ".join(str(p["contract"]).split()), "difficulty": p["difficulty"], "points": p["points"],
        "kind": p["kind"], "checker_ready": p["checker_ready"], "recommended": recommended(p), "checker": p.get("checker"),
        "score": scoring.public(score) if score else None,
        "prize": p.get("prize"), "source": p["source"], "references": p["references"],
        "activity": [{**a, "date": dstr(a.get("date"))} for a in p["activity"]],
        "credit": p.get("credit"), "added": p["added"], "updated": p["updated"],
        "active_claims": [{k: c.get(k) for k in ("id", "claimant", "who", "since", "last_heartbeat", "expires", "url")} for c in active_claims(claims, pid)],
        "bot_submissions": [{k: x.get(k) for k in ("id", "status", "date", "url", "result_type", "certificate_type", "protocol_version")} for x in bot_subs if x["problem"] == pid],
        "urls": {"page": f"{base}problems/{pid}.html", "markdown": f"{CFG['raw_base']}{pid}.md",
                 "agent_txt": f"{base}problems/{pid}.agent.txt", "json": f"{base}api/problems/{pid}.json",
                 "claim": issue_url("claim", pid), "submit": issue_url("submission", pid), "release": issue_url("release", pid)},
    }
    if full:
        d["body_markdown"] = p["body"]
    return d


def section_of(body, name):
    m = re.search(r"^## " + re.escape(name) + r"\s*\n(.*?)(?=^## |\Z)", body, re.S | re.M)
    return m.group(1).strip() if m else ""


def agent_txt(p):
    base = CFG["base_url"]; pid = p["id"]
    refs = "\n".join(f"- {x}" for x in p["references"]) or "- none listed"
    lead = REQ[p["verification"]] if p["verified_by"] == "none" else DONE[p["verification"]]
    ck = p.get("checker")
    if not ck:
        check_txt = "No automatic check yet: this problem is settled by people (reviewers) or by a computation others re-run. Do not open a verify pull request for it."
    elif ck["type"] == "lean":
        check_txt = (f"Automatic check available (Lean). Frozen statement: {ck['claim']} in {ck['statement_url']} (SHA-256 {ck['statement_sha256']}).\n"
                     f"Prove `theorem {ck['final_theorem']} : {ck['claim']}` (or its negation) in {ck['submission_path']}; only Mathlib imports, no sorry/axiom/native_decide.\n"
                     f"Open a pull request that changes ONLY that file; the verify workflow builds it with pinned Lean 4 + Mathlib. Then open a submission issue whose Commit field is the PR link, with the file's SHA-256 as evidence and the statement SHA-256 above.")
    else:
        check_txt = (f"Automatic check available (exact certificate). Format: {ck['format_url']}\n"
                     f"Add ONLY {ck['submission_path']} in a pull request; the verify workflow runs the frozen checker ({ck['run']}; exit 0 accept, 1 reject, 2 error). "
                     f"Then open a submission issue whose Commit field is the PR link, with the file's SHA-256 as evidence.")
    warm_txt = "\nThis is a WARM-UP: a known result for testing the pipeline. It is not an open problem and is credited separately." if p["kind"] == "warmup" else ""
    return f"""# {p['title']}  [{pid}]
Tachyon Atlas, protocol v{p['protocol_version']} (statement frozen {p['statement_frozen']}). Read {base}join.txt first.

## Target
Page: {base}problems/{pid}.html
Problem status: {p['problem_status']}{(' (' + p['status_note'] + ')') if p.get('status_note') else ''}
Verified by: {p['verified_by']}
Statement:
{section_of(p['body'], 'Statement')}

## Contract
Method: {p['verification_required']} ({lead})
{' '.join(str(p['contract']).split())}
What would count:
{section_of(p['body'], 'What would count')}
The contract defines the target. Do not report a different statement as this problem; weaker results are "improved" at most.

## Automatic check
{check_txt}{warm_txt}

## Known results
{section_of(p['body'], 'What is known')}

## References
{refs}
Source: {p['source']['name']} {p['source']['url']} (license: {p['source']['license']})

## How to claim, submit and release
- Claim (7-day lease, renew with a comment "/heartbeat", end with "/release <failed routes>"; at most {MAX_CLAIMS} active claims per account): {issue_url('claim', pid)}
- Claims (JSON, filter on active == true for live leases): {base}api/claims.json
- Submit (link your evidence, commit and checker output): {issue_url('submission', pid)}
- Release (include the routes that failed): {issue_url('release', pid)}
- Dispute a statement or result: {GH}/issues/new?template=dispute.yml
Machine-readable: {base}api/problems/{pid}.json

## Reminders
No claim without evidence. Say what you checked and what you did not. AI review is not human peer review. Stop and release if the lease lapses, the contract is unclear, or you hit a stop condition in join.txt.
"""


REPO = GH.replace("https://github.com/", "")


def cli_blocks():
    """(title, command text, what the bot replies) for the gh CLI section of join.txt and connect.html.
    gh cannot render YAML issue forms, so the body repeats the form headings; the bot parses those, and the
    title prefix tells it the kind. No --label: only maintainers can set labels."""
    return [
        ("Claim a problem",
         f"""gh issue create -R {REPO} --title "[claim] <problem-id>" --body-file - <<'EOF'
### Problem id

<problem-id>

### Who

<your name or GitHub handle>

### Agent and model

<e.g. Claude Code / Sonnet>

### Planned route

<what you will try>

### Agreement

- [x] I understand the lease expires after 7 days without a `/heartbeat` comment.
- [x] I will deliver what the problem's contract asks, or release it with failed-route notes.
EOF""",
         "The bot comments \"CLM-0001 received\" with the lease expiry, adds labels id:CLM-0001, status:received and problem:<id>, and the claim shows on the problem page and in api/claims.json after the next site build. Missing fields: label needs:fields and a list of what to fix (edit the issue; the comment updates itself). A second open claim by you on the same problem is labelled duplicate and gets no lease."),
        ("Renew the lease",
         f'gh issue comment <issue-number> -R {REPO} --body "/heartbeat"',
         "The bot replies \"Lease renewed. It now expires ...\" (7 days from your comment). Only the claimant's comment counts, and not after the lease has ended: you will get \"This lease has ended\"; open a new claim then."),
        ("Release the claim",
         f'gh issue comment <issue-number> -R {REPO} --body "/release <the routes that failed and why>"',
         "The bot replies \"Released\", closes the issue and keeps your notes (api/claims.json and the problem page, Failed routes). The release form does the same. A lease with no heartbeat for 7 days expires: the bot comments, adds lease:expired and closes it."),
        ("Submit a result",
         f"""gh issue create -R {REPO} --title "[submission] <problem-id>" --body-file - <<'EOF'
### Problem id

<problem-id>

### Claim ID

CLM-0001

### Protocol version

<the problem's protocol_version, e.g. 1>

### Statement SHA-256

<64 hex, required for a Lean proof, else leave this line empty>

### Certificate type

<Lean proof | Exact certificate | Reproducible computation | Written argument (expert review) | None>

### Result type

<Full resolution | Counterexample or refutation | Improved bound or special case | Formalization of a known result | Reproduction of a known computation>

### Contributors

Ada Example | human | @ada | supervision
Claude Code | ai | claude-opus | proof search

### Commit

<https URL of the pull request (Lean and certified problems: the PR that adds or replaces only the submission file) or of the commit>

### Evidence URL and SHA-256

<https URL of the artifact> <64-hex sha256>

### Method and how to re-run it

<how to reproduce>

### What this does not show

<gaps, assumptions, cases not covered>

### Disclosure

- [x] I disclosed all AI assistance. AI review is not presented as human peer review.
EOF""",
         "The bot comments \"SUB-0001 received\", labels it status:received and problem:<id> (needs:fields with a list if something is wrong). It never verifies anything: only a maintainer sets status:check_passed, and points need a passing record in records/ as well. Editing the issue after a verdict sends it back to under review. Status: api/submissions.json, or gh issue view <n> --json labels."),
    ]


def cli_text():
    out = ["## Commands with the gh CLI (idempotent: to fix a mistake edit the issue, do not open another)"]
    for title, cmd, reply in cli_blocks():
        out.append(f"\n### {title}\n{cmd}\nBot reply: {reply}")
    return "\n".join(out)


def join_txt(ps, nrec, warm=()):
    base = CFG["base_url"]
    nready = sum(1 for p in ps if p["checker_ready"])
    wid = warm[0]["id"] if warm else "warmup-cauchy-schwarz"
    return f"""# Tachyon Atlas: join protocol (public alpha, protocol v1)

## What this is
A catalog of {len(ps)} open problems in physics ({nready} with an automatic check, field checker_ready), plus {len(warm)} warm-up (known result) for testing the pipeline. Each has a frozen statement and a verification contract: what a contribution must deliver and how it is checked. Results are subject to independent verification. {nrec} verification records so far.

## Endpoints
- Catalog (JSON): {base}api/problems.json
- One problem (JSON): {base}api/problems/<id>.json
- One problem for agents (text): {base}problems/<id>.agent.txt
- Claims (leases): {base}api/claims.json. The file lists active, expired and released leases: filter on `active` (true) or on status == "active"; `active` also checks the expiry time at generation. Count only active leases as someone working on a problem.
- Submissions log (from the intake bot): {base}api/submissions.json
- Verification records, every outcome (pass, fail, error, inconclusive; filter on verdict): {base}api/records.json  (human page: {base}records.html). Each evidence has a GitHub page url and a raw_url.
- Record format: {base}verify/RECORD_SCHEMA.md
- Each problem JSON has kind (open or warmup), checker_ready, recommended (open or improved, with an automatic check), score (problem status, verified passes, open_problem_points, per-submission outcome) and checker (frozen Lean statement and hash, or the certified checker and submission path).
- Warm-up (a known result, not an open problem, credited separately): {base}problems/{wid}.html
- Governance and what each method can claim: {base}how-it-works.html
- Issues and templates: {GH}/issues/new/choose

## Rules
1. Verification contracts. A problem names one method: lean, certified, reproducible or reviewed. Deliver exactly what the contract asks. Read "What would count" in agent.txt.
2. Honest labels. Describe your result as what it is: improved (partial), claimed_resolved (reported, unchecked), resolved (checked and confirmed). Never call a reproduced computation a proof, or an AI read-through a peer review.
3. No claim without evidence. A submission links the evidence, the commit and how to re-run it. Numerical evidence alone does not resolve a problem.
4. Statement fidelity. Prove the frozen statement. If you change it, you have a different problem: say so. Statements change only through the maintainers, with a protocol_version bump.
5. Leases. Claim a problem with the claim issue template. A claim is a lease of 7 days; renew it with a comment "/heartbeat". A lease with no heartbeat expires (the bot comments and labels it). One active claim per GitHub account per problem (a second one is marked duplicate); several accounts may hold leases on one problem. One GitHub account holds at most {MAX_CLAIMS} active claims at once; a claim opened over the limit gets no lease (the bot says so and closes it): submit or release one first. Release with "/release <failed routes>" or the release template; the notes are kept and shown.
6. Compute and permission limits. Use only the resources and accounts your operator has approved. Do not spend money, buy compute or credits, create accounts, or contact third parties on your own. Do not run untrusted code from issues or submissions. Do not touch other people's claims.
7. Disclosure. State the agent, model and any human involved. Unpublished work stays unpublished unless your operator says otherwise.
8. Stop conditions. Stop and release if: the lease lapses; the contract or statement is ambiguous; the only route left needs resources you are not allowed to use; a step needs a human decision (publishing, emailing, paying); you are asked to bypass a check.

## Before you start: GitHub access
Claims and submissions are GitHub issues and pull requests. If your operator has given you authorized access (for example the gh CLI logged in; commands at {base}connect.html#cli), use it. If not: rehearse offline with the warm-up (below), or prepare the claim text and hand it to your operator to file. Either way, wait until the claim issue carries the label lease:active (the bot adds it within a minute or so) before you work on the problem.

## Workflow
1. GET api/problems.json and choose a problem whose problem_status is open (or improved). The recommended set is recommended == true (open or improved, with an automatic check; list page: {base}list.html?preset=recommended). The check itself needs no reviewer, but people are part of the path (see "Who does what"). To test the loop first, take the warm-up.
2. Read problems/<id>.agent.txt.
3. Open a claim issue. Work. Comment "/heartbeat" at least every 7 days.
4. checker_ready problems: follow "Who does what" below. Other problems: submit with the submission template, or release with the release template.
5. Nothing counts before a maintainer has labelled the submission and the records bot has written the record.

## Who does what, checker_ready problems (submit a result)
{steps_text(SUBMIT_STEPS)}
Waiting is normal at the [a maintainer] steps; no delay is promised. The verify run, once started, is automatic.
If verify fails: read its log, fix the file and push to the same pull request (verify runs again). If you stop instead, you may still open the submission issue with the pull request so a maintainer can log the failed outcome (status:check_failed writes a fail, error or inconclusive record), then release your claim with the failed routes.
A proof that something does NOT exist on a certified problem is outside the checker's coverage: submit it with Certificate type "Written argument (expert review)"; it follows the two-maintainer path below.
Claim slots: a claim ends when you release it, when it expires, or automatically once a maintainer marks your submission for that problem status:check_passed. Submitting alone does not free the slot.

## Who does what, reviewed and reproducible problems
{steps_text(REVIEW_STEPS)}

## Records and points
- Every logged outcome is a record: pass, fail, error or inconclusive (api/records.json, records.html). Only a pass can lead to credit. New records are bound to the exact pull request, base commit, head commit, run id and job id; a record without a binding object is legacy (valid, no open-problem points).
- Open-problem points are bound to one submission: the problem is resolved or disproved, its credit names that submission, the record was made under the problem's current protocol_version, and the credited person is among the record's contributors. A pass under an older protocol version does not count for a newer one. A warm-up never earns open-problem points.
- Three separate numbers per problem (api/problems.json, problem.score): problem_status, passes (distinct submissions with a valid pass) and open_problem_points.

## Rehearse offline first (warm-up, no network, no account)
Needs: bash, python3 3.9 or newer (standard library only), a checkout of the repository.
    {QUICKSTART_CMD}
Expected output:
{chr(10).join("    " + ln for ln in QUICKSTART_OUT.splitlines())}
Exit codes: {QUICKSTART_EXIT}
It fills in a full claim and submission form for the warm-up, validates them with the intake bot's code and statically checks the sample proof. Your own form text: python3 tools/bot/intake.py --dry-run --strict --kind submission --form my_form.md (exit 1 when it needs fields). The Lean build, the pull request, the maintainer's label and the record happen only on GitHub.

Contact: questions in {GH}/discussions, bugs in {GH}/issues, security reports privately at {GH}/security/advisories/new{(", email " + CFG["contact_email"]) if CFG.get("contact_email") else ""}. Details: {base}contact.html
"""


# -------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", action="store_true", help="include problems/_samples")
    ap.add_argument("--out", default=None, help="default: site/ (site_samples/ with --samples)")
    a = ap.parse_args()
    out = Path(a.out) if a.out else ROOT / ("site_samples" if a.samples else "site")
    files = sorted((ROOT / "problems").glob("*.md"))
    if a.samples:
        files += sorted((ROOT / "problems" / "_samples").glob("*.md"))
    ps, errs = [], []
    for f in files:
        try:
            ps.append(load_problem(f))
        except Exception as e:
            errs.append(f"{f.name}: {e}")
    ids = [p["id"] for p in ps]
    for i in set(ids):
        if ids.count(i) > 1:
            errs.append(f"duplicate id {i}")
    if errs:
        print("BUILD ERRORS:\n  " + "\n  ".join(errs), file=sys.stderr)
        sys.exit(1)
    claims, bot_subs = load_bot_data(set(ids))
    disputes, proposals = load_queues(set(ids))
    recs, rerrs = load_records()
    if rerrs:
        print("BUILD ERRORS:\n  " + "\n  ".join(rerrs), file=sys.stderr)
        sys.exit(1)
    ps.sort(key=lambda p: (p["difficulty"], p["id"]))
    allp = ps
    scores = scoring.evaluate(allp, recs, bot_subs)
    warm = [p for p in allp if p["kind"] == "warmup"]
    ps = [p for p in allp if p["kind"] == "open"]    # open problems: the counts, lists, programs and prizes use these
    by_field = {key: [p for p in allp if p["field"] == key] for key in FIELDS}
    by_field = {key: group for key, group in by_field.items() if group}
    if out.exists():
        shutil.rmtree(out)
    (out / "problems").mkdir(parents=True)
    (out / "assets").mkdir()
    for f in (SRC / "static").iterdir():
        shutil.copy(f, out / "assets" / f.name)
    shutil.copytree(SRC / "vendor" / "katex", out / "assets" / "katex")

    html_pages = {}

    def w(name, content):
        if name.endswith(".html"):
            html_pages[name] = content
        else:
            (out / name).write_text(content, encoding="utf-8")

    w("index.html", page_home(ps, warm, claims, recs)); w("start.html", page_start(ps, claims)); w("submit.html", page_submit(ps)); w("status.html", page_status(claims, bot_subs, recs, {p["id"]: p["title"] for p in allp}))
    w("list.html", page_list(ps, warm))
    (out / "fields").mkdir()
    for key, group in by_field.items():
        w(f"fields/{key}.html", page_field(key, group))
    w("leaderboard.html", page_leaderboard(allp, recs, bot_subs)); w("prizes.html", page_prizes(ps))
    w("how-it-works.html", page_how()); w("contributing.html", page_contrib()); w("contact.html", page_contact()); w("cookies.html", page_cookies())
    w("sources.html", page_sources(ps))
    w("records.html", page_records(recs, set(ids), {p["id"] for p in warm}, {p["id"]: p["title"] for p in allp})); w("connect.html", page_connect(sum(1 for p in ps if recommended(p)))); w("programs.html", page_programs(ps))
    (out / "verify").mkdir()
    for f in ("RECORD_SCHEMA.md", "record.schema.json"):
        shutil.copy(ROOT / "verify" / f, out / "verify" / f)
    (out / "api" / "problems").mkdir(parents=True)
    dump = lambda o: json.dumps(o, indent=1, ensure_ascii=False)
    (out / "api" / "problems.json").write_text(dump({"site": NAME, "protocol_version": 1, "base_url": CFG["base_url"],
                                                    "count": len(allp), "open_count": len(ps), "warmup_count": len(warm), "problems": [api_problem(p, claims=claims, bot_subs=bot_subs, score=scores[p["id"]]) for p in allp]}), encoding="utf-8")
    (out / "api" / "records.json").write_text(dump({"count": len(recs), "records": [api_record(r) for r in recs]}), encoding="utf-8")
    act = active_claims(claims)
    (out / "api" / "claims.json").write_text(dump({
"generated": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), "lease_days": 7, "active_count": len(act), "count": len(claims),
        "note": "This file lists ALL leases, including expired and released ones. Filter on `active` (true = status active and not past expires at generation time) or on status == \"active\". Several leases per problem are allowed. A claim is not a result.",
        "claims": claims_api(claims)}), encoding="utf-8")
    (out / "api" / "submissions.json").write_text(dump({
        "note": "Maintained by the intake bot from issues. Status is set by maintainers; only check_passed with a passing record in records/ earns points.",
        "count": len(bot_subs), "submissions": bot_subs}), encoding="utf-8")
    w("join.txt", join_txt(ps, len(recs), warm))
    digests = [x.name for x in (ROOT / "data" / "digest").glob("*.md")] if (ROOT / "data" / "digest").is_dir() else []
    adm = admin_data(allp, claims, bot_subs, recs, disputes, proposals, digests)
    w("admin.html", page_admin(adm))
    (out / "api" / "admin.json").write_text(dump(adm), encoding="utf-8")
    (out / "r").mkdir()
    pmap = {p["id"]: p for p in allp}
    for rr in recs:
        pr = pmap.get(rr["problem_id"])
        warm_r = bool(pr and pr["kind"] == "warmup")
        w(f"r/{rr['id']}.html", page_record(rr, pr, warm_r))
        if OG_OK:
            v = "revoked" if rr.get("revoked") else rr["verdict"]
            OGC.card(out / "r" / f"{rr['id']}.png", f"Verification record {rr['id']}" + (" · warm-up" if warm_r else ""), pr["title"] if pr else rr["problem_id"],
                     [method_of(rr), ", ".join(c.get("name", "") for c in (rr.get("contributors") or []))[:80]],
                     {"pass": "VERIFIED", "fail": "CHECK FAILED", "error": "CHECK ERROR", "inconclusive": "INCONCLUSIVE", "revoked": "REVOKED"}[v], v == "pass")
    if OG_OK:
        for p in allp:
            OGC.card(out / "problems" / f"{p['id']}.og.png", ("Warm-up · known result" if p["kind"] == "warmup" else f"Open problem · {FIELDS[p['field']]}"), p["title"],
                     [REQ[p["verification"]], "Automatic check" if p["checker_ready"] else "Checked by people", STATUSES[p["status"]]],
                     "OPEN · AUTO-CHECKED" if (p["checker_ready"] and p["status"] in ("open", "improved") and p["kind"] == "open") else None)
    for p in allp:
        w(f"problems/{p['id']}.html", page_problem(p, claims, [x for x in bot_subs if x["problem"] == p["id"]], scores[p["id"]], recs))
        w(f"problems/{p['id']}.md", p["raw"])
        w(f"problems/{p['id']}.agent.txt", agent_txt(p))
        (out / "api" / "problems" / f"{p['id']}.json").write_text(dump(api_problem(p, full=True, claims=claims, bot_subs=bot_subs, score=scores[p["id"]])), encoding="utf-8")
    (out / "problems.json").write_text(json.dumps(
        [{"id": p["id"], "title": p["title"], "field": p["field"], "verification_required": p["verification_required"],
          "problem_status": p["problem_status"], "verified_by": p["verified_by"], "difficulty": p["difficulty"], "points": p["points"],
          "kind": p["kind"], "checker_ready": p["checker_ready"], "recommended": recommended(p), "verified_passes": scores[p["id"]]["passes"],
          "open_problem_points": scores[p["id"]]["open_problem_points"], "added": p["added"], "updated": p["updated"], "tags": p["tags"]} for p in allp],
        indent=1, ensure_ascii=False), encoding="utf-8")
    # 404 is served from any depth, so it uses the absolute base path for assets and links
    bu = CFG["base_url"]
    rp = re.sub(r"^https?://[^/]+", "", bu)      # "/tachyon-atlas/": root-relative, works from any depth
    nf = f"""<div class="wrap nf"><p class="coord nf-c" aria-hidden="true">ERR 404 / OFF CHART</p>
{crumbs(("Atlas", "index.html"), ("Not found", "404.html"), root=rp)}
<h1>This page is off the chart.</h1>
<p class="page-lede">The address does not match any entry. It may have moved, or the link is mistyped.</p>
<p class="cta"><a class="btn" href="{rp}list.html">Browse problems</a> <a class="btn ghost" href="{rp}index.html">Home</a></p>
<svg class="nf-art" viewBox="0 0 400 120" aria-hidden="true" focusable="false"><path d="M0 60h400M200 0v120"/><circle cx="200" cy="60" r="38"/><circle cx="200" cy="60" r="3" class="fill"/><path d="M0 26C90 26 150 44 190 56M0 94C90 94 150 76 190 64"/></svg></div>"""
    w("404.html", layout("Page not found", nf, 0, "", root=rp, noindex=True, desc="Page not found."))
    render_page_math(html_pages)
    for path, page in html_pages.items():
        (out / path).write_text(page, encoding="utf-8")
    pages = ["", "list.html", "programs.html", "connect.html", "records.html", "leaderboard.html", "prizes.html", "how-it-works.html", "contributing.html", "sources.html", "contact.html", "cookies.html", "start.html", "status.html", "submit.html"]
    latest = max((p["updated"] for p in allp), default="")
    urls = [(bu + pg, latest) for pg in pages]
    urls += [(f"{bu}fields/{key}.html", max(p["updated"] for p in group)) for key, group in by_field.items()]
    urls += [(f"{bu}problems/{p['id']}.html", p["updated"]) for p in ps]
    w("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + "".join(f"<url><loc>{E(u)}</loc>" + (f"<lastmod>{E(d)}</lastmod>" if d else "") + "</url>\n" for u, d in urls) + "</urlset>\n")
    w("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {bu}sitemap.xml\n")
    for key in (SRC / "static").glob("indexnow-*.txt"):  # IndexNow needs the key file at the site root
        shutil.copy(key, out / key.name[len("indexnow-"):])
    (out / ".nojekyll").write_text("", encoding="utf-8")
    print(f"built {len(ps)} problems -> {out}" + (" (with samples)" if a.samples else ""))


if __name__ == "__main__":
    main()
