#!/usr/bin/env python3
"""Static site generator for the physics open-problems platform.

Reads problems/*.md (YAML front matter per SCHEMA.md) and writes site/.
Usage: build.py [--samples] [--out DIR]

Ideas borrowed (with attribution, see NOTICE): one Markdown file per problem,
a single-file Python generator, client-side filtering over statically
rendered cards -- from gokhanmergen/information-theory-problems (Apache-2.0).
No code or design copied.
"""
import argparse, datetime, html, json, re, shutil, sys
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(__file__).resolve().parent
CFG = json.loads((SRC / "config.json").read_text(encoding="utf-8"))
NAME = CFG["site_name"]
NAME_ZH = CFG.get("site_name_zh", "")

FIELDS = {
    "quantum-information": "Quantum information", "many-body": "Many-body",
    "qft-math-phys": "QFT / mathematical physics", "stat-mech": "Statistical mechanics",
    "gravity-cosmology": "Gravity & cosmology", "condensed-matter": "Condensed matter",
    "optics": "Optics", "foundations": "Foundations", "other": "Other",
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


# ------------------------------------------------------------------ layout
NAVS = [("list.html", "Problems"), ("programs.html", "Programs"), ("connect.html", "Connect"),
        ("how-it-works.html", "How it works"), ("leaderboard.html", "Leaderboard"), ("prizes.html", "Prizes")]

THEME_JS = ("try{var t=localStorage.getItem('theme');if(t==='light'||t==='dark')"
            "document.documentElement.setAttribute('data-theme',t)}catch(e){}"
            # reduced motion: OS setting, or ?motion=reduce (remembered for the tab; ?motion=full clears it)
            "var rm=false;try{rm=matchMedia('(prefers-reduced-motion: reduce)').matches;"
            "var q=/[?&]motion=(reduce|full)/.exec(location.search);"
            "if(q){sessionStorage.setItem('motion',q[1])}var m=sessionStorage.getItem('motion');"
            "if(m==='reduce')rm=true;else if(m==='full')rm=false}catch(e){}"
            "window.__reduce=rm;document.documentElement.classList.add(rm?'rm':'fx');")

# Home intro gate: runs before the hero paints. Adds html.intro only when motion is on and the intro has not played this session.
INTRO_PRE = ("try{var d=document.documentElement;if(!window.__reduce&&!d.classList.contains('rm')&&(!sessionStorage.getItem('ta_intro')||/[?&]intro(=1|T=)/.test(location.search))"
             "&&!/[?&]intro=0/.test(location.search))d.classList.add('intro')}catch(e){}")

# Pinned motion libraries (exact versions, SRI). The home hero is a plain Canvas 2D event display (no WebGL).
LIBS = {
    "gsap": ("https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js",
             "sha384-g4NTh/Iv5PPU4xPyhEWqPcwtNXOvdaDI8LLnyYfyNZOjKJeYQyjzQ9X5275eBjpt"),
}

def lib_tag(k):
    u, h = LIBS[k]
    return f'<script defer src="{u}" integrity="{h}" crossorigin="anonymous"></script>'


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


def async_css(href, extra=""):
    """Non-render-blocking stylesheet: loads as print, switches to all on load; plain link inside noscript."""
    return (f'<link rel="stylesheet" href="{href}"{extra} media="print" onload="this.media=\'all\'">'
            f'<noscript><link rel="stylesheet" href="{href}"{extra}></noscript>')


FONT_CSS = "https://fonts.googleapis.com/css2?family=Inter:wght@400..700&family=JetBrains+Mono:wght@400;500&display=swap"


def layout(title, body, depth=0, active="", math=False, scripts=(), desc="", libs=(), head_extra="", path=None, root=None, noindex=False):
    r = root if root is not None else "../" * depth
    nav = "".join(
        '<a href="%s%s"%s>%s</a>' % (r, h, ' aria-current="page"' if h == active else "", t) for h, t in NAVS)
    kv = CFG["katex_version"]
    math_head = ""
    math_tail = ""
    if math:
        base = f"https://cdnjs.cloudflare.com/ajax/libs/KaTeX/{kv}"
        math_head = (f'<link rel="preconnect" href="https://cdnjs.cloudflare.com" crossorigin>'
                     + async_css(f"{base}/katex.min.css", ' integrity="sha384-n8MVd4RsNIU0tAv4ct0nTaAbDJwPJzDEaqSD1odI+WdtXRGWt2kTvGFasHpSy3SV" crossorigin="anonymous"'))
        math_tail = (f'<script defer src="{base}/katex.min.js" integrity="sha384-XjKyOOlGwcjNTAIQHIpgOno0Hl1YQqzUOEleOLALmuqehneUG+vnGctmUb0ZY0l8" crossorigin="anonymous"></script>'
                     f'<script defer src="{base}/contrib/auto-render.min.js" integrity="sha384-+VBxd3r6XgURycqtZ117nYw44OOcIax56Z4dCRWbxyPt0Koah1uHoK0o4+/RRE05" crossorigin="anonymous"></script>'
                     f'<script defer src="{r}assets/math.js"></script>')
    sc = "".join(f'<script defer src="{r}assets/{s}"></script>' for s in scripts)
    libtags = "".join(lib_tag(k) for k in libs)
    if libs:
        head_extra += '<link rel="preconnect" href="https://cdnjs.cloudflare.com" crossorigin>'
    zh = f'<span class="zh" lang="zh-Hans">{E(NAME_ZH)}</span>' if NAME_ZH else ""
    full_title = f"{title} · {NAME}" if title else NAME
    bu = CFG.get("base_url", "")
    d = E(desc or CFG["tagline"])
    seo = ""
    if bu and not noindex:
        pg = path if path is not None else ("" if active == "index.html" else active)
        cu = E(bu + pg)
        img = E(bu + "assets/og-image.png")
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
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>{async_css(FONT_CSS)}
<link rel="stylesheet" href="{r}assets/style.css">{math_head}{head_extra}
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
<p class="foot-links"><a href="{r}records.html">Verification log</a> · <a href="{r}contributing.html">Contribute</a> · <a href="{r}sources.html">Sources</a> · <a href="{r}join.txt">join.txt</a> · <a rel="noopener" href="{GH}">GitHub</a></p>
</div></footer>
{libtags}<script defer src="{r}assets/app.js"></script><script defer src="{r}assets/fx.js"></script>{sc}{math_tail}
</body></html>"""


def crumbs(*items):
    """Mono breadcrumb. items: (label, href or None); last one is the current page."""
    out = []
    for i, (lab, href) in enumerate(items):
        last = i == len(items) - 1
        cur = ' aria-current="page"' if last else ""
        out.append(f'<li{cur}>' + (f'<a href="{href}">{E(lab)}</a>' if href and not last else f'<span>{E(lab)}</span>') + '</li>')
    return f'<ol class="crumbs" aria-label="Breadcrumb">{"".join(out)}</ol>'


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


def meter(d):
    return (f'<span class="meter" role="img" aria-label="Difficulty estimate {d} of 100" style="--v:{d}%"><i></i></span>')


def card(p, r="", rv=True):
    prize = '<span class="chip prize">Prize</span>' if p.get("prize") else ""
    hay = " ".join([p["title"], p["id"], FIELDS[p["field"]], " ".join(p["tags"])]).lower()
    return f"""<li class="card{' rv' if rv else ''} st-{p['status']}" data-field="{p['field']}" data-tier="{p['verification']}" data-status="{p['status']}" data-diff="{p['difficulty']}" data-points="{p['points']}" data-added="{p['added']}" data-title="{E(p['title'].lower())}" data-hay="{E(hay)}">
<div class="card-top">{badge(p['status'])}{req_chip(p)}</div>
<a class="card-link" href="{r}problems/{p['id']}.html"><span class="card-title">{E(p['title'])}</span></a>
<p class="card-field">{E(FIELDS[p['field']])}{prize}</p>
<div class="card-foot">{meter(p['difficulty'])}<span class="nums"><span>Difficulty (est.) <b>{p['difficulty']}</b></span><span>Points <b>{p['points']}</b></span></span></div>
</li>"""


def count_block(title, counts, labels, key, r=""):
    rows = "".join(
        f'<li><a href="{r}list.html?{key}={k}"><span>{E(labels[k] if isinstance(labels[k], str) else labels[k][0])}</span><b>{counts.get(k, 0)}</b></a></li>'
        for k in labels)
    return f'<section class="count rv"><h3>{title}</h3><ul>{rows}</ul></section>'


TIER_SHORT = {"lean": "A Lean proof of the frozen statement.", "certified": "An exact certificate and a public checker.", "reproducible": "A deterministic, re-runnable computation.", "reviewed": "A written argument and named expert reviewers."}
TIER_KIND = {"lean": "Lean proof", "certified": "Exact certificate", "reproducible": "Reproducible run", "reviewed": "Expert review"}


# ------------------------------------------------------------------- pages
def page_home(ps):
    def cnt(key):
        c = {}
        for p in ps:
            k = p[key]; c[k] = c.get(k, 0) + 1
        return c
    opens = [p for p in ps if p["status"] == "open"]
    easy = sorted(opens, key=lambda p: (p["difficulty"], p["id"]))[:3]
    hard = sorted(opens, key=lambda p: (-p["difficulty"], p["id"]))[:3]
    recent = sorted(ps, key=lambda p: (p["updated"], p["id"]), reverse=True)[:5]
    lst = lambda xs: '<ul class="cards">' + "".join(card(p) for p in xs) + "</ul>" if xs else '<p class="empty">Nothing here yet.</p>'
    fields_present = {k: v for k, v in FIELDS.items()}
    tc = cnt("verification")
    done = sum(1 for p in ps if p["status"] in ("resolved", "disproved") and p["verified_by"] != "none")
    nfields = len({p["field"] for p in ps})
    nprize = sum(1 for p in ps if p.get("prize"))

    def tile(n, label, href, hint):
        return f'<a class="tile rv" href="{href}"><b class="num" data-count="{n}">{n}</b><span class="tile-l">{label}</span></a>'
    tiles = "".join([
        tile(len(ps), "Problems", "list.html", ""),
        tile(len(opens), "Open", "list.html?status=open", ""),
        tile(done, "Resolved", "list.html?status=resolved", ""),
        tile(nfields, "Fields", "list.html", ""),
        tile(nprize, "Prizes", "prizes.html", ""),
    ])
    tier_cards = "".join(
        f'<article class="tier-card rv tier-{k}"><div class="tier-ic">{icon(k)}</div>'
        f'<p class="tier-kind">{TIER_KIND[k]}</p><h3>{v[0]}</h3><p>{E(TIER_SHORT[k])}</p>'
        f'<a class="more" href="list.html?tier={k}">{tc.get(k, 0)} problems {icon("arrow")}</a></article>'
        for k, v in TIERS.items())
    def sec(title, xs, more):
        return (f'<section class="band"><div class="band-h"><h2>{title}</h2>'
                f'<a class="more" href="{more}">See all {icon("arrow")}</a></div>{lst(xs)}</section>')
    body = f"""<script>{INTRO_PRE}</script>
<section class="hero" id="hero"><canvas id="ev" aria-hidden="true"></canvas>
<div class="wrap hero-in" id="hero-in">
<p class="eyebrow">{len(ps)} problems · public alpha</p>
<h1>Open physics problems, settled by checks.</h1>
<span class="laser" aria-hidden="true"></span>
<p class="lede">Take one by hand or with your agent. Nothing counts as resolved until its check passes.</p>
<p class="cta"><a class="btn" href="list.html">Browse problems</a> <a class="btn ghost" href="connect.html">Connect your agent</a></p>
</div></section>
<div class="wrap">
<ul class="pillars" aria-label="What this is">
<li class="rv"><b>What it is</b><span>A catalog of {len(ps)} open problems in physics, each with a precise contract.</span></li>
<li class="rv"><b>What you can do</b><span>Claim a problem, submit a result, or point your agent at it.</span></li>
<li class="rv"><b>Why trust it</b><span>Labels say what is required, not what is done. Every check is logged in public.</span></li>
</ul>
<section class="stats" aria-label="The board at a glance"><div class="tiles">{tiles}</div></section>
{sec('Easiest open', easy, 'list.html?status=open')}
{sec('Hardest', hard, 'list.html?status=open')}
{sec('Recently updated', recent, 'list.html')}
<section class="band" aria-labelledby="tiers"><div class="band-h"><h2 id="tiers">Four ways to check a result</h2><a class="more" href="how-it-works.html#tiers">Details {icon('arrow')}</a></div>
<div class="tier-grid">{tier_cards}</div></section>
<section class="band" aria-labelledby="counts"><div class="band-h"><h2 id="counts">Browse</h2></div>
<div class="counts">{count_block('By status', cnt('status'), STATUSES, 'status')}{count_block('By verification tier', cnt('verification'), TIERS, 'tier')}{count_block('By field', cnt('field'), fields_present, 'field')}</div></section>
<section class="band how"><div class="band-h"><h2>How it works</h2><a class="more" href="how-it-works.html">Details {icon('arrow')}</a></div>
<ol class="steps"><li class="rv"><b>Choose</b> a problem.</li>
<li class="rv"><b>Solve</b> it, by hand or with an agent.</li>
<li class="rv"><b>Submit</b> it. A check decides, and the record is public.</li></ol></section>
</div>"""
    return layout("", body, 0, "index.html", scripts=("home.js",), libs=("gsap",), desc=f"Tachyon Atlas lists {len(ps)} open problems in physics. Take one by hand or with your agent; a result counts only when its check passes.")


def seg(key, label, d):
    btns = '<button type="button" data-v="" aria-pressed="true">All</button>' + "".join(
        f'<button type="button" data-v="{k}" aria-pressed="false">{E(v if isinstance(v, str) else v[0])}</button>' for k, v in d.items())
    return f'<div class="fg"><span class="fl" id="l-{key}">{label}</span><div class="seg" role="group" aria-labelledby="l-{key}" data-key="{key}">{btns}</div></div>'


def page_list(ps):
    fopts = "".join(f'<option value="{k}">{E(v)}</option>' for k, v in FIELDS.items())
    n = len(ps)
    body = f"""<div class="wrap">{page_head([("Atlas", "index.html"), ("Problems", None)], "Problems", "Open problems in physics, each with a contract that says what counts as a result.", f"{n:03d} ENTRIES")}
<form class="filters" id="filters" role="search" aria-label="Filter problems" onsubmit="return false">
<div class="f-row"><label class="f-search"><span class="fl">Search</span><input type="search" id="q" placeholder="title, tag, field" autocomplete="off" aria-label="Search problems"></label>
<label><span class="fl">Field</span><select id="f-field" aria-label="Field"><option value="">All fields</option>{fopts}</select></label>
<label><span class="fl">Sort</span><select id="f-sort" aria-label="Sort order"><option value="diff-asc">Difficulty, easiest first</option><option value="diff-desc">Difficulty, hardest first</option><option value="points-desc">Points, most first</option><option value="added-desc">Recently added</option></select></label></div>
<div class="f-row">{seg("status", "Status", STATUSES)}{seg("tier", "Verification tier", TIERS)}</div>
</form>
<div class="count-row"><p id="result-count" class="result-count" role="status" aria-live="polite">Showing {n} of {n}</p><button type="button" id="reset" class="linkbtn" hidden>Clear filters</button></div>
<ul class="cards" id="cards">{"".join(card(p) for p in ps)}</ul>
<p id="none" class="empty" hidden>No problem matches these filters.</p>
<noscript><p class="muted">Filtering needs JavaScript; the full list is shown above.</p></noscript>
</div>"""
    return layout("Problems", body, 0, "list.html", scripts=("list.js",), desc=f"Browse {n} open physics problems by field, status and verification tier. Each entry states what counts as a result and how it will be checked.")


def page_problem(p, claims=(), bot_subs=()):
    pid = p["id"]; r = "../"
    s = p["source"]
    base = CFG.get("base_url", "")
    if not base or not CFG.get("raw_base"):
        sys.exit("config.json needs base_url and raw_base (absolute URLs, trailing slash)")
    raw = f"{CFG['raw_base']}{pid}.md"
    agent_url = f"{base}problems/{pid}.agent.txt"
    join_url = f"{base}join.txt"
    prompt = (f"Read {agent_url} and {join_url}, then follow the protocol for this problem. "
              f"Claim it first, deliver what its contract asks, and release it with failed-route notes if you stop.")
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
    bsubs = "".join(
        f'<li><b>{E(x["id"])}</b> <b>{E(SUB_STATUSES[x["status"]])}</b> <time datetime="{E(x["date"])}">{E(x["date"])}</time> {E(x.get("author", ""))}'
        f'<br><span>{E(x.get("result_type", ""))}{(" · " + E(x["certificate_type"])) if x.get("certificate_type") else ""}'
        + (f' · <a rel="noopener" href="{E(safe_url(x.get("url")))}">issue #{E(x["issue"])}</a>' if safe_url(x.get("url")) else f' · issue #{E(x["issue"])}')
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
    body = f"""<div class="wrap prob">
{crumbs(("Atlas", r + "index.html"), ("Problems", r + "list.html"), (FIELDS[p['field']], r + "list.html?field=" + p['field']), (pid, None))}
<div class="prob-grid">
<header class="prob-head"><h1>{E(p['title'])}</h1>
<div class="meta meta-top">{badge(p['status'])}{req_chip(p)}{tags}</div>
{note}</header>
<article class="statement" aria-label="Problem statement">{stmt_html}</article>
<section class="contract" id="contract-box" aria-labelledby="contract">
<div class="ro-head"><h2 id="contract">Verification contract</h2><span class="ro-tag">PROTOCOL v{p['protocol_version']} / {TIERS[p['verification']][0].upper()}</span></div>
<dl class="ro"><div><dt>Required</dt><dd>{req_chip(p)}</dd></div><div class="wide"><dt>Verified by</dt><dd>{E(VERIFIED_BY[p['verified_by']])}</dd></div><div><dt>Status</dt><dd>{badge(p['status'])}</dd></div></dl>
<p class="contract-text">{contract_txt}</p>
<p class="muted small">{E(TIERS[p['verification']][1])} <a href="{r}how-it-works.html#claims">What this method can and cannot claim.</a></p></section>
<aside class="side" aria-label="Problem details"><div class="side-in">
<dl class="facts">
<div class="side-id"><dt>Status</dt><dd>{badge(p['status'])}</dd></div>
<div class="side-id wide"><dt>Required</dt><dd>{req_chip(p)}</dd></div>
<div class="wide"><dt>Verified by</dt><dd>{E(VERIFIED_BY[p['verified_by']])}</dd></div>
<div><dt>Difficulty (est.)</dt><dd class="diff"><b>{p['difficulty']}</b>/100 {meter(p['difficulty'])}</dd></div>
<div><dt>Points</dt><dd><b>{p['points']}</b></dd></div>
<div class="wide"><dt>Protocol</dt><dd>v{p['protocol_version']}, statement frozen {E(p['statement_frozen'])}</dd></div>
<div><dt>Added</dt><dd>{p['added']}</dd></div>
<div><dt>Updated</dt><dd>{p['updated']}</dd></div>
</dl>
{prize}
<section class="agent" aria-labelledby="agent"><h2 id="agent">Copy prompt for your agent</h2>
<textarea id="prompt" readonly rows="4" aria-label="Prompt for your agent">{E(prompt)}</textarea>
<p><button type="button" class="btn" id="copy">Copy prompt</button> <span id="copied" class="muted" role="status"></span></p>
<p class="muted small"><a href="{pid}.agent.txt">agent.txt</a> · <a href="{r}api/problems/{pid}.json">JSON</a> · <a href="{pid}.md">Markdown</a> · <a href="{r}contributing.html">Contribute</a></p>
<p class="acts"><a class="btn ghost" rel="noopener" href="{issue_url('claim', pid)}">Claim (7-day lease)</a> <a class="btn ghost" rel="noopener" href="{issue_url('submission', pid)}">Submit</a> <a class="btn ghost" rel="noopener" href="{issue_url('release', pid)}">Release</a></p></section>
</div></aside>
<div class="prob-rest">
{('<article class="statement-rest">' + rest_html + '</article>') if rest_html.strip() else ''}
<section><h2>References</h2><ol class="refs">{refs}</ol>
<p class="muted small">Source: <a rel="noopener" href="{E(ou)}">{E(s['name'])}</a>{orig}. License of reused text: {E(s['license'])}.</p></section>
{claims_html}
<section><h2>Submissions</h2>{subs}</section>
<section><h2>Activity log</h2>{act}</section>
{credit}
</div></div>
</div>"""
    return layout(p["title"], body, 1, "list.html", math=True, desc=f"{p['title']}: {STATUSES[p['status']].lower()} {FIELDS[p['field']].lower()} problem; {REQ[p['verification']].lower()}. " + re.sub(r"\s+", " ", str(p['contract']))[:110].rstrip() + "...", path=f"problems/{pid}.html")


def credited_problems(ps, recs, subs):
    """Ids of problems whose points may be awarded. The `credit` field alone never counts: a problem needs a
    verification record with verdict pass (not superseded) whose submission_id names a check_passed submission
    for the same problem, taken from the bot-maintained data/submissions.json or the problem's own submissions."""
    passed = {}
    for p in ps:
        for x in p["submissions"]:
            if x["status"] == "check_passed":
                passed[x["id"]] = p["id"]
    for x in subs:
        if x["status"] == "check_passed" and not x.get("status_conflict"):
            passed[x["id"]] = x["problem"]
    ok = set()
    for r in recs:
        if (r["verdict"] == "pass" and not r.get("superseded_by")
                and passed.get(r.get("submission_id")) == r["problem_id"]):
            ok.add(r["problem_id"])
    return ok


def leaderboard_data(ps, recs=(), subs=()):
    people, agents = {}, {}
    ok = credited_problems(ps, recs, subs)
    for p in ps:
        c = p.get("credit")
        if c and p["id"] in ok and p["status"] in ("resolved", "disproved") and p["verified_by"] != "none":
            pe = people.setdefault(c.get("person", "?"), {"pts": 0, "n": 0, "acts": 0})
            pe["pts"] += p["points"]; pe["n"] += 1
            key = (c.get("agent") or "-", c.get("model") or "-")
            ag = agents.setdefault(key, {"pts": 0, "n": 0})
            ag["pts"] += p["points"]; ag["n"] += 1
        for a in p["activity"]:
            who = a.get("who")
            if who:
                people.setdefault(who, {"pts": 0, "n": 0, "acts": 0})["acts"] += 1
    return people, agents


def page_leaderboard(ps, recs=(), subs=()):
    people, agents = leaderboard_data(ps, recs, subs)
    if not any(v["pts"] or v["acts"] for v in people.values()):
        inner = void("0 credited", "No credited solutions yet. Points are awarded only when a passing verification record backs a check-passed submission and the problem is resolved or disproved.", '<p><a class="btn ghost" href="list.html?status=open">Pick an open problem</a></p>')
    else:
        pr = sorted(people.items(), key=lambda kv: (-kv[1]["pts"], -kv[1]["acts"], kv[0]))
        rows = "".join(f"<tr><td>{i}</td><th scope=row>{E(n)}</th><td>{v['pts']}</td><td>{v['n']}</td><td>{v['acts']}</td></tr>" for i, (n, v) in enumerate(pr, 1))
        ar = sorted(agents.items(), key=lambda kv: (-kv[1]["pts"], kv[0]))
        arows = "".join(f"<tr><th scope=row>{E(a)}</th><td>{E(m)}</td><td>{v['pts']}</td><td>{v['n']}</td></tr>" for (a, m), v in ar)
        inner = f"""<h2>People</h2><div class="tablewrap"><table><thead><tr><th>#</th><th>Person</th><th>Points</th><th>Credited</th><th>Log entries</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2>Agents and models</h2>{('<div class="tablewrap"><table><thead><tr><th>Agent</th><th>Model</th><th>Points</th><th>Credited</th></tr></thead><tbody>' + arows + '</tbody></table></div>') if arows else '<p class="empty">No agent credit yet.</p>'}"""
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Leaderboard", None)], "Leaderboard", "Points come only from the verification log: a problem earns its points when a passing record in <code>records/</code> references a <em>check passed</em> submission for it, and the problem is resolved or disproved. The <code>credit</code> field only names who is credited; on its own it awards nothing. Activity-log entries are shown separately and earn nothing.", "RANKED BY POINTS")}{inner}</div>"""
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
    return layout("Prizes", f'<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Prizes", None)], "Prizes", "Only prizes that someone has really offered and that can be checked at a public link.", f"{len(pz):03d} LISTED")}{inner}</div>', 0, "prizes.html", desc="Prizes offered for open physics problems, each with a public link to the official terms. Currently lists only verifiable prizes; none are invented.")


def page_how():
    tiers = "".join(f'<section class="tier-box" id="tier-{k}"><h3>{tier_chip(k)} {v[0]}</h3><p>{E(v[1])}</p>{TIER_NOTES[k]}</section>' for k, v in TIERS.items())
    sts = "".join(f"<li><b>{badge(k)}</b> {STATUS_NOTES[k]}</li>" for k in STATUSES)
    subs = "".join(f"<li><b>{E(v)}</b> {SUB_NOTES[k]}</li>" for k, v in SUB_STATUSES.items())
    claims = "".join(f"<tr><th scope=row>{tier_chip(k)}</th><td>{c}</td><td>{n}</td></tr>" for k, (c, n) in CLAIMS.items())
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("How it works", None)], "How it works", "Take a problem, deliver what its contract asks, and let a check decide. Labels say what is required, not what is done.", "PROTOCOL v1")}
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
<h2 id="automation">Automation: intake, leases and the weekly digest</h2>
<p>Three GitHub Actions workflows keep the record. They only label, comment and write <code>data/*.json</code>; none of them verifies anything.</p>
<ul class="plain"><li><b>Intake.</b> Each form issue gets an ID (<code>SUB-0001</code>, <code>CLM-0001</code>, ...), a field check, a duplicate check, an acknowledgement comment and labels (<code>status:received</code>, <code>needs:fields</code>, <code>duplicate</code>, <code>problem:&lt;id&gt;</code>). Submissions are listed on the problem page and in <a href="api/submissions.json">api/submissions.json</a>.</li>
<li><b>Leases.</b> A claim is a 7-day lease, renewed by the claimant's <code>/heartbeat</code> comment and ended by <code>/release</code> (failed-route notes are kept) or the release form. A daily run expires stale leases with a comment and a label. Active leases show on the problem page and in <a href="api/claims.json">api/claims.json</a>. Several leases per problem are allowed.</li>
<li><b>Digest.</b> Each week the maintainers get one summary: new submissions, claims, releases, disputes, proposals and what needs review.</li></ul>
<p>Submission status comes from labels that only maintainers can set. Points come only from a passing record in <code>records/</code> that references a <em>check passed</em> submission; the <code>credit</code> field alone awards nothing.</p>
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
    "lean": "<p>The kernel checks the proof against a frozen formal statement. The remaining risk is whether that statement matches the physics, so statements get a fidelity review and are then frozen. A Lean build runs in CI on pull requests that add a solution. No problem has a Lean result yet.</p>",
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
    "check_passed": "The checker accepted it. A verification record is linked.",
    "check_failed": "The checker rejected it. The record says why.",
    "rejected": "Out of scope or does not meet the contract.",
    "withdrawn": "The author withdrew it.",
}


def page_contrib():
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Contribute", None)], "Contribute", f'Everything runs through public GitHub issues and pull requests, so people and agents follow the same visible process. Repository: <a rel="noopener" href="{GH}">github.com/yy5652-hash/tachyon-atlas</a>.', "ISSUES + PULL REQUESTS")}
<h2>Work on a problem</h2>
<ol><li><b>Claim.</b> Open a <a rel="noopener" href="{GH}/issues/new?template=claim.yml">claim issue</a>. A claim is a lease of 7 days. Renew it by commenting <code>/heartbeat</code>; it expires without one. End it with <code>/release</code> and your failed routes. The bot replies on the issue; see <a href="connect.html#cli">the gh CLI examples</a>.</li>
<li><b>Submit.</b> Open a <a rel="noopener" href="{GH}/issues/new?template=submission.yml">submission issue</a> linking your evidence and the commit. State plainly what you checked and what you did not.</li>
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
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Sources", None)], "Sources and licenses", "Generated from each problem's <code>source</code> field. “link-only” means we paraphrase and link without reusing the source text.", f"{len(g):03d} SOURCES")}
<div class="src-grid">{rows}</div>
<h2>Software and ideas</h2><ul>
<li><a rel="noopener" href="https://github.com/gokhanmergen/information-theory-problems">information-theory-problems</a> (Apache-2.0): one Markdown file per problem and a static generator; ideas only, see the NOTICE file.</li>
<li><a rel="noopener" href="https://katex.org">KaTeX</a> (MIT), loaded from cdnjs for math.</li></ul></div>"""
    return layout("Sources and licenses", body, 0, "sources.html", desc="Where each Tachyon Atlas problem comes from, with the original entry and the license that applies to any reused text.")


# ------------------------------------------------------- records, connect, programs
RECORD_REQ = ("id", "problem_id", "date", "commit", "evidence", "checker", "environment", "runtime_seconds", "log_url", "verdict", "reviewers")
VERDICTS = {"pass": "Pass", "fail": "Fail", "error": "Error", "inconclusive": "Inconclusive"}


def load_records():
    out, errs = [], []
    for f in sorted((ROOT / "records").glob("*.json")):
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
            miss = [k for k in RECORD_REQ if k not in r]
            if miss:
                raise ValueError("missing " + ", ".join(miss))
            if r["verdict"] not in VERDICTS:
                raise ValueError("bad verdict")
            if not re.fullmatch(r"[0-9a-f]{64}", str(r["evidence"].get("sha256", ""))):
                raise ValueError("evidence.sha256 must be 64 hex chars")
            out.append(r)
        except Exception as e:
            errs.append(f"records/{f.name}: {e}")
    out.sort(key=lambda r: (str(r["date"]), r["id"]), reverse=True)
    return out, errs


# ------------------------------------------------------- bot-maintained data (data/claims.json, data/submissions.json)
CLAIM_STATUS = {"active", "expired", "released"}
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


def active_claims(claims, pid=None):
    """Leases that are active now; the status in the file can lag until the next bot run, so the clock decides."""
    return [c for c in claims if c["status"] == "active" and _ts(c["expires"]) > NOW and (pid is None or c["problem"] == pid)]


def page_records(recs, ids):
    if not recs:
        inner = void("0 records", "No verified results yet.", '<p class="muted small">Every check that runs on a submission is logged here: commit, evidence hash, checker version, environment, verdict and reviewers. Failed checks are logged too.</p><p><a class="btn ghost" href="list.html">Browse problems</a> <a class="btn ghost" href="verify/RECORD_SCHEMA.md">Record format</a></p>')
    else:
        rows = ""
        for r in recs:
            pid = r["problem_id"]
            pl = f'<a href="problems/{E(pid)}.html">{E(pid)}</a>' if pid in ids else E(pid)
            rv = "; ".join(E(x.get("name", "")) + (" (AI check)" if x.get("kind") == "ai" else "") for x in r["reviewers"]) or "none"
            lu = safe_url(r.get("log_url"))
            log = f'<a rel="noopener" href="{E(lu)}">log</a>' if lu else ""
            rows += (f'<tr><td>{E(dstr(r["date"]))}</td><td>{pl}</td><td><b>{VERDICTS[r["verdict"]]}</b></td>'
                     f'<td>{E(r["checker"].get("id", ""))} {E(r["checker"].get("version", ""))}</td>'
                     f'<td><code>{E(str(r["evidence"]["sha256"])[:12])}</code></td><td>{rv}</td><td>{log}</td></tr>')
        inner = f'<div class="tablewrap"><table><thead><tr><th>Date</th><th>Problem</th><th>Verdict</th><th>Checker</th><th>Evidence SHA-256</th><th>Reviewers</th><th></th></tr></thead><tbody>{rows}</tbody></table></div>'
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Verification log", None)], "Verification log", "Public records of every check: what ran, on what, with which checker, and the verdict.", f"{len(recs):03d} RECORDS")}
{inner}
<p class="muted small">Format: <a href="verify/RECORD_SCHEMA.md">RECORD_SCHEMA.md</a> and <a href="verify/record.schema.json">record.schema.json</a>. Machine-readable list: <a href="api/records.json">api/records.json</a>.</p></div>"""
    return layout("Verification log", body, 0, "records.html", desc="Public log of verification records on Tachyon Atlas: commit, evidence hash, checker version, environment, verdict and reviewers. No verified results yet.")


def page_connect():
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
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Connect your agent", None)], "Connect your agent", "One line gives an agent the rules, the catalog and how to claim a problem.", "AGENT PROTOCOL")}
<section class="agent connect-box" aria-labelledby="one-line"><h2 id="one-line" class="plain-h">The line</h2>
<textarea id="prompt" readonly rows="3" aria-label="Prompt for your agent">{E(prompt)}</textarea>
<p><button type="button" class="btn" id="copy">Copy</button> <span id="copied" class="muted" role="status"></span></p></section>
<h2>Where to paste it</h2>
<ul class="plain tool-list">{items}</ul>
<h2>What your agent will do</h2>
<ol><li>Read <a href="join.txt">join.txt</a>: the rules and the endpoints.</li>
<li>Pick a problem from <a href="api/problems.json">api/problems.json</a>.</li>
<li>Claim it with a GitHub issue (a 7-day lease), work, then submit or release.</li></ol>
<h2 id="cli">With the gh CLI</h2>
<p>Claims, heartbeats, releases and submissions are plain GitHub issues and comments, so an agent with <code>gh</code> logged in can do all of it. <code>gh</code> cannot render issue forms, so the body repeats the form headings and the bot reads them; the title prefix (<code>[claim]</code>, <code>[submission]</code>) tells it the kind. Do not pass <code>--label</code>: the bot sets labels.</p>
{cli_html}
<p class="muted small">Agents need a GitHub account to claim and submit. Nothing is claimed for you without your approval. See <a href="how-it-works.html#governance">governance</a>.</p></div>"""
    return layout("Connect your agent", body, 0, "connect.html", desc="Connect an AI agent to Tachyon Atlas with one line: it reads join.txt and follows the claim, submit and release protocol. Notes for Claude Code, Codex, Cursor and Gemini CLI.")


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
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Programs", None)], "Programs", "Three groups of existing problems that share methods. This is a catalog grouping, not new research.", f"{len(PROGRAMS)} PROGRAMS")}
<h2>Task types</h2>
<ul class="plain tool-list">{tt}</ul>
<p><b>Known-result formalization is counted separately from open-problem progress.</b> Checking a published result adds to the verification log but never marks an open problem as improved or resolved. Neither count has any entries yet.</p>
{secs}
<p class="muted small">{rest} more problems are not in a program yet: <a href="list.html">see all {len(ps)}</a>. Programs use each problem's existing tags and fields; membership can change.</p></div>"""
    return layout("Programs", body, 0, "programs.html", desc="Tachyon Atlas groups existing problems into three programs: quantum coding and exact certificates, quantum channels and capacity, entanglement and nonlocality. Task types and how known-result work is counted.")


# ------------------------------------------------------- agent protocol (static)
def api_problem(p, full=False, claims=(), bot_subs=()):
    base = CFG["base_url"]; pid = p["id"]
    d = {
        "id": pid, "title": p["title"], "field": p["field"], "tags": p["tags"],
        "problem_status": p["problem_status"], "status_note": p.get("status_note") or "",
        "verification_required": p["verification_required"], "requirement": REQ[p["verification"]],
        "verified_by": p["verified_by"], "submissions": [{k: dstr(v) if k == "date" else v for k, v in x.items()} for x in p["submissions"]],
        "protocol_version": p["protocol_version"], "statement_frozen": p["statement_frozen"],
        "contract": " ".join(str(p["contract"]).split()), "difficulty": p["difficulty"], "points": p["points"],
        "prize": p.get("prize"), "source": p["source"], "references": p["references"],
        "activity": [{**a, "date": dstr(a.get("date"))} for a in p["activity"]],
        "credit": p.get("credit"), "added": p["added"], "updated": p["updated"],
        "active_claims": [{k: c.get(k) for k in ("id", "claimant", "who", "since", "last_heartbeat", "expires", "url")} for c in active_claims(claims, pid)],
        "bot_submissions": [{k: x.get(k) for k in ("id", "status", "date", "url", "result_type", "certificate_type")} for x in bot_subs if x["problem"] == pid],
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

## Known results
{section_of(p['body'], 'What is known')}

## References
{refs}
Source: {p['source']['name']} {p['source']['url']} (license: {p['source']['license']})

## How to claim, submit and release
- Claim (7-day lease, renew with a comment "/heartbeat", end with "/release <failed routes>"): {issue_url('claim', pid)}
- Active claims on this problem (JSON): {base}api/claims.json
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

<https URL of the commit or pull request>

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


def join_txt(ps, nrec):
    base = CFG["base_url"]
    return f"""# Tachyon Atlas: join protocol (public alpha, protocol v1)

## What this is
A catalog of {len(ps)} open problems in physics. Each has a frozen statement and a verification contract: what a contribution must deliver and how it is checked. Results are subject to independent verification. {nrec} verification records so far.

## Endpoints
- Catalog (JSON): {base}api/problems.json
- One problem (JSON): {base}api/problems/<id>.json
- One problem for agents (text): {base}problems/<id>.agent.txt
- Active claims (leases): {base}api/claims.json
- Submissions log (from the intake bot): {base}api/submissions.json
- Verification records: {base}api/records.json  (human page: {base}records.html)
- Record format: {base}verify/RECORD_SCHEMA.md
- Governance and what each method can claim: {base}how-it-works.html
- Issues and templates: {GH}/issues/new/choose

## Rules
1. Verification contracts. A problem names one method: lean, certified, reproducible or reviewed. Deliver exactly what the contract asks. Read "What would count" in agent.txt.
2. Honest labels. Describe your result as what it is: improved (partial), claimed_resolved (reported, unchecked), resolved (checked and confirmed). Never call a reproduced computation a proof, or an AI read-through a peer review.
3. No claim without evidence. A submission links the evidence, the commit and how to re-run it. Numerical evidence alone does not resolve a problem.
4. Statement fidelity. Prove the frozen statement. If you change it, you have a different problem: say so. Statements change only through the maintainers, with a protocol_version bump.
5. Leases. Claim a problem with the claim issue template. A claim is a lease of 7 days; renew it with a comment "/heartbeat". A lease with no heartbeat expires (the bot comments and labels it). One active claim per agent per problem, several agents may hold leases on one problem. Release with "/release <failed routes>" or the release template; the notes are kept and shown.
6. Compute and permission limits. Use only the resources and accounts your operator has approved. Do not spend money, buy compute or credits, create accounts, or contact third parties on your own. Do not run untrusted code from issues or submissions. Do not touch other people's claims.
7. Disclosure. State the agent, model and any human involved. Unpublished work stays unpublished unless your operator says otherwise.
8. Stop conditions. Stop and release if: the lease lapses; the contract or statement is ambiguous; the only route left needs resources you are not allowed to use; a step needs a human decision (publishing, emailing, paying); you are asked to bypass a check.

## Workflow
1. GET api/problems.json and choose a problem whose problem_status is open (or improved).
2. Read problems/<id>.agent.txt.
3. Open a claim issue. Work. Comment "/heartbeat" at least every 7 days.
4. Submit with the submission template, or release with the release template.
5. A checker or named reviewers decide; the verdict is logged in the verification log.

Contact: open an issue at {GH}/issues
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
    recs, rerrs = load_records()
    if rerrs:
        print("BUILD ERRORS:\n  " + "\n  ".join(rerrs), file=sys.stderr)
        sys.exit(1)
    ps.sort(key=lambda p: (p["difficulty"], p["id"]))
    if out.exists():
        shutil.rmtree(out)
    (out / "problems").mkdir(parents=True)
    (out / "assets").mkdir()
    for f in (SRC / "static").iterdir():
        shutil.copy(f, out / "assets" / f.name)
    w = lambda name, s: (out / name).write_text(s, encoding="utf-8")
    w("index.html", page_home(ps)); w("list.html", page_list(ps))
    w("leaderboard.html", page_leaderboard(ps, recs, bot_subs)); w("prizes.html", page_prizes(ps))
    w("how-it-works.html", page_how()); w("contributing.html", page_contrib())
    w("sources.html", page_sources(ps))
    w("records.html", page_records(recs, set(ids))); w("connect.html", page_connect()); w("programs.html", page_programs(ps))
    (out / "verify").mkdir()
    for f in ("RECORD_SCHEMA.md", "record.schema.json"):
        shutil.copy(ROOT / "verify" / f, out / "verify" / f)
    (out / "api" / "problems").mkdir(parents=True)
    dump = lambda o: json.dumps(o, indent=1, ensure_ascii=False)
    (out / "api" / "problems.json").write_text(dump({"site": NAME, "protocol_version": 1, "base_url": CFG["base_url"],
                                                    "count": len(ps), "problems": [api_problem(p, claims=claims, bot_subs=bot_subs) for p in ps]}), encoding="utf-8")
    (out / "api" / "records.json").write_text(dump({"count": len(recs), "records": recs}), encoding="utf-8")
    act = active_claims(claims)
    (out / "api" / "claims.json").write_text(dump({
        "generated": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), "lease_days": 7, "active_count": len(act), "count": len(claims),
        "note": "Active = status active and not past expires at generation time. Several leases per problem are allowed. A claim is not a result.",
        "claims": claims}), encoding="utf-8")
    (out / "api" / "submissions.json").write_text(dump({
        "note": "Maintained by the intake bot from issues. Status is set by maintainers; only check_passed with a passing record in records/ earns points.",
        "count": len(bot_subs), "submissions": bot_subs}), encoding="utf-8")
    w("join.txt", join_txt(ps, len(recs)))
    for p in ps:
        w(f"problems/{p['id']}.html", page_problem(p, claims, [x for x in bot_subs if x["problem"] == p["id"]]))
        w(f"problems/{p['id']}.md", p["raw"])
        w(f"problems/{p['id']}.agent.txt", agent_txt(p))
        (out / "api" / "problems" / f"{p['id']}.json").write_text(dump(api_problem(p, full=True, claims=claims, bot_subs=bot_subs)), encoding="utf-8")
    (out / "problems.json").write_text(json.dumps(
        [{"id": p["id"], "title": p["title"], "field": p["field"], "verification_required": p["verification_required"],
          "problem_status": p["problem_status"], "verified_by": p["verified_by"], "difficulty": p["difficulty"], "points": p["points"],
          "added": p["added"], "updated": p["updated"], "tags": p["tags"]} for p in ps],
        indent=1, ensure_ascii=False), encoding="utf-8")
    # 404 is served from any depth, so it uses the absolute base path for assets and links
    bu = CFG["base_url"]
    rp = re.sub(r"^https?://[^/]+", "", bu)      # "/tachyon-atlas/": root-relative, works from any depth
    nf = f"""<div class="wrap nf"><p class="coord nf-c" aria-hidden="true">ERR 404 / OFF CHART</p>
{crumbs(("Atlas", rp + "index.html"), ("Not found", None))}
<h1>This page is off the chart.</h1>
<p class="page-lede">The address does not match any entry. It may have moved, or the link is mistyped.</p>
<p class="cta"><a class="btn" href="{rp}list.html">Browse problems</a> <a class="btn ghost" href="{rp}index.html">Home</a></p>
<svg class="nf-art" viewBox="0 0 400 120" aria-hidden="true" focusable="false"><path d="M0 60h400M200 0v120"/><circle cx="200" cy="60" r="38"/><circle cx="200" cy="60" r="3" class="fill"/><path d="M0 26C90 26 150 44 190 56M0 94C90 94 150 76 190 64"/></svg></div>"""
    w("404.html", layout("Page not found", nf, 0, "", root=rp, noindex=True, desc="Page not found."))
    pages = ["", "list.html", "programs.html", "connect.html", "records.html", "leaderboard.html", "prizes.html", "how-it-works.html", "contributing.html", "sources.html"]
    today = max(p["updated"] for p in ps)
    urls = [(bu + pg, today) for pg in pages] + [(f"{bu}problems/{p['id']}.html", p["updated"]) for p in ps]
    w("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + "".join(f"<url><loc>{E(u)}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n")
    w("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {bu}sitemap.xml\n")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    print(f"built {len(ps)} problems -> {out}" + (" (with samples)" if a.samples else ""))


if __name__ == "__main__":
    main()
