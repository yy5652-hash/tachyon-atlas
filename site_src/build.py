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
    "reviewed": ("Reviewed", "A written argument that named reviewers have examined. Never auto-solved."),
}
STATUSES = {
    "open": "Open", "claimed": "Claimed", "verified": "Verified",
    "solved": "Solved", "disproved": "Disproved",
}
EVENTS = {"took", "handed_back", "note", "claimed", "verified"}
EVENT_LABEL = {"took": "Took it", "handed_back": "Handed back", "note": "Note",
               "claimed": "Claimed a result", "verified": "Verified"}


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
    for k in ("id", "title", "field", "source", "verification", "contract", "status", "difficulty", "added"):
        if k not in meta or meta[k] in (None, ""):
            errs.append(f"missing field '{k}'")
    if meta.get("id") != pid:
        errs.append(f"id {meta.get('id')!r} != filename {pid!r}")
    if not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", pid):
        errs.append("id must be lowercase kebab-case")
    if meta.get("field") not in FIELDS:
        errs.append(f"bad field {meta.get('field')!r}")
    if meta.get("verification") not in TIERS:
        errs.append(f"bad verification {meta.get('verification')!r}")
    if meta.get("status") not in STATUSES:
        errs.append(f"bad status {meta.get('status')!r}")
    d = meta.get("difficulty")
    if not isinstance(d, int) or isinstance(d, bool) or not 1 <= d <= 100:
        errs.append("difficulty must be an integer 1-100")
    if meta.get("verification") == "reviewed" and meta.get("status") == "solved":
        errs.append("tier 'reviewed' can never be 'solved'")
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
NAVS = [("list.html", "Problems"), ("leaderboard.html", "Leaderboard"), ("prizes.html", "Prizes"),
        ("how-it-works.html", "How it works"), ("contributing.html", "Contribute"), ("sources.html", "Sources")]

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
<p>A local draft. Problem entries are paraphrased or linked from the sources listed on the <a href="{r}sources.html">sources page</a>; nothing here is a claim of a new result. Difficulty and points are rough estimates.</p>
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


def badge(status):
    return f'<span class="badge st-{status}"><i class="dot" aria-hidden="true"></i>{STATUSES[status]}</span>'


def tier_chip(t):
    return f'<span class="tier-mark tier-{t}">{icon(t)}<span>{TIERS[t][0]}</span></span>'


def meter(d):
    return (f'<span class="meter" role="img" aria-label="Difficulty estimate {d} of 100" style="--v:{d}%"><i></i></span>')


def card(p, r="", rv=True):
    prize = '<span class="chip prize">Prize</span>' if p.get("prize") else ""
    hay = " ".join([p["title"], p["id"], FIELDS[p["field"]], " ".join(p["tags"])]).lower()
    return f"""<li class="card{' rv' if rv else ''} st-{p['status']}" data-field="{p['field']}" data-tier="{p['verification']}" data-status="{p['status']}" data-diff="{p['difficulty']}" data-points="{p['points']}" data-added="{p['added']}" data-title="{E(p['title'].lower())}" data-hay="{E(hay)}">
<div class="card-top">{badge(p['status'])}{tier_chip(p['verification'])}</div>
<a class="card-link" href="{r}problems/{p['id']}.html"><span class="card-title">{E(p['title'])}</span></a>
<p class="card-field">{E(FIELDS[p['field']])}{prize}</p>
<div class="card-foot">{meter(p['difficulty'])}<span class="nums"><span>Difficulty (est.) <b>{p['difficulty']}</b></span><span>Points <b>{p['points']}</b></span></span></div>
</li>"""


def count_block(title, counts, labels, key, r=""):
    rows = "".join(
        f'<li><a href="{r}list.html?{key}={k}"><span>{E(labels[k] if isinstance(labels[k], str) else labels[k][0])}</span><b>{counts.get(k, 0)}</b></a></li>'
        for k in labels)
    return f'<section class="count rv"><h3>{title}</h3><ul>{rows}</ul></section>'


TIER_SHORT = {"lean": "Proof checked by Lean", "certified": "Exact result, public checker", "reproducible": "Re-runnable computation", "reviewed": "Argument signed off by reviewers"}
TIER_KIND = {"lean": "Machine-checked", "certified": "Machine-checkable", "reproducible": "Re-runnable", "reviewed": "Human-reviewed"}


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
    done = sum(1 for p in ps if p["status"] in ("verified", "solved", "disproved"))
    nfields = len({p["field"] for p in ps})
    nprize = sum(1 for p in ps if p.get("prize"))

    def tile(n, label, href, hint):
        return f'<a class="tile rv" href="{href}"><b class="num" data-count="{n}">{n}</b><span class="tile-l">{label}</span></a>'
    tiles = "".join([
        tile(len(ps), "Problems", "list.html", ""),
        tile(len(opens), "Open", "list.html?status=open", ""),
        tile(done, "Solved", "list.html?status=verified", ""),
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
<p class="eyebrow">{len(ps)} problems</p>
<h1>Physics problems, settled by checks.</h1>
<span class="laser" aria-hidden="true"></span>
<p class="lede">Pick one. Deliver what its contract asks.</p>
<p class="cta"><a class="btn" href="list.html">Browse problems</a> <a class="btn ghost" href="how-it-works.html">How it works</a></p>
</div></section>
<div class="wrap">
<section class="stats" aria-label="The board at a glance"><div class="tiles">{tiles}</div></section>
{sec('Easiest open', easy, 'list.html?status=open')}
{sec('Hardest', hard, 'list.html?status=open')}
{sec('Recently updated', recent, 'list.html')}
<section class="band" aria-labelledby="tiers"><div class="band-h"><h2 id="tiers">Four ways to settle one</h2><a class="more" href="how-it-works.html#tiers">Details {icon('arrow')}</a></div>
<div class="tier-grid">{tier_cards}</div></section>
<section class="band" aria-labelledby="counts"><div class="band-h"><h2 id="counts">Browse</h2></div>
<div class="counts">{count_block('By status', cnt('status'), STATUSES, 'status')}{count_block('By verification tier', cnt('verification'), TIERS, 'tier')}{count_block('By field', cnt('field'), fields_present, 'field')}</div></section>
<section class="band how"><div class="band-h"><h2>How it works</h2><a class="more" href="how-it-works.html">Details {icon('arrow')}</a></div>
<ol class="steps"><li class="rv"><b>Choose</b> a problem.</li>
<li class="rv"><b>Solve</b> it, by hand or with an agent.</li>
<li class="rv"><b>Submit</b> a pull request. Checks decide.</li></ol></section>
</div>"""
    return layout("", body, 0, "index.html", scripts=("home.js",), libs=("gsap",), desc=f"Tachyon Atlas lists {len(ps)} open problems in physics. Pick one and deliver what its contract asks; machine-checkable results are settled by checks.")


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
    return layout("Problems", body, 0, "list.html", scripts=("list.js",), desc=f"Browse {n} open physics problems by field, status and verification tier. Each entry states what counts as a machine-checkable or honestly labelled result.")


def page_problem(p):
    pid = p["id"]; r = "../"
    s = p["source"]
    base = CFG.get("base_url", "")
    if not base or not CFG.get("raw_base"):
        sys.exit("config.json needs base_url and raw_base (absolute URLs, trailing slash)")
    raw = f"{CFG['raw_base']}{pid}.md"
    contrib = f"{base}contributing.html"
    prompt = (f"Read {raw} and {contrib}, then work on this problem following its verification contract; "
              f"log your progress and hand it back with a note if you stop.")
    refs = "".join(f"<li>{E(x)}</li>" for x in p["references"]) or '<li class="none">None listed.</li>'
    act = "".join(
        f'<li><time datetime="{E(dstr(a.get("date")))}">{E(dstr(a.get("date")))}</time> <b class="ev ev-{a["event"]}">{EVENT_LABEL[a["event"]]}</b> '
        f'{E(a.get("who", ""))}{(" with " + E(a.get("agent")) + (" / " + E(a.get("model")) if a.get("model") else "")) if a.get("agent") else ""}'
        f'<br><span>{E(a.get("text", ""))}</span></li>' for a in p["activity"])
    act = f'<ol class="log">{act}</ol>' if act else '<p class="empty">No activity yet. Be the first to take it.</p>'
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
<div class="meta meta-top">{badge(p['status'])}{tier_chip(p['verification'])}{tags}</div>
{note}</header>
<article class="statement" aria-label="Problem statement">{stmt_html}</article>
<section class="contract" id="contract-box" aria-labelledby="contract">
<div class="ro-head"><h2 id="contract">Verification contract</h2><span class="ro-tag">TIER {list(TIERS).index(p['verification']) + 1:02d} / {TIERS[p['verification']][0].upper()}</span></div>
<dl class="ro"><div><dt>Tier</dt><dd>{tier_chip(p['verification'])}</dd></div><div><dt>Evidence</dt><dd>{TIER_KIND[p['verification']]}</dd></div><div><dt>Status</dt><dd>{badge(p['status'])}</dd></div></dl>
<p class="contract-text">{contract_txt}</p>
<p class="muted small">{E(TIERS[p['verification']][1])} <a href="{r}how-it-works.html#tiers">What this tier does and does not prove.</a></p></section>
<aside class="side" aria-label="Problem details"><div class="side-in">
<dl class="facts">
<div class="side-id"><dt>Status</dt><dd>{badge(p['status'])}</dd></div>
<div class="side-id"><dt>Tier</dt><dd>{tier_chip(p['verification'])}</dd></div>
<div><dt>Difficulty (est.)</dt><dd class="diff"><b>{p['difficulty']}</b>/100 {meter(p['difficulty'])}</dd></div>
<div><dt>Points</dt><dd><b>{p['points']}</b></dd></div>
<div><dt>Added</dt><dd>{p['added']}</dd></div>
<div><dt>Updated</dt><dd>{p['updated']}</dd></div>
</dl>
{prize}
<section class="agent" aria-labelledby="agent"><h2 id="agent">Copy prompt for your agent</h2>
<textarea id="prompt" readonly rows="4" aria-label="Prompt for your agent">{E(prompt)}</textarea>
<p><button type="button" class="btn" id="copy">Copy prompt</button> <span id="copied" class="muted" role="status"></span></p>
<p class="muted small">Raw file: <a href="{pid}.md">problems/{pid}.md</a> · <a href="{r}contributing.html">How to contribute</a></p></section>
</div></aside>
<div class="prob-rest">
{('<article class="statement-rest">' + rest_html + '</article>') if rest_html.strip() else ''}
<section><h2>References</h2><ol class="refs">{refs}</ol>
<p class="muted small">Source: <a rel="noopener" href="{E(ou)}">{E(s['name'])}</a>{orig}. License of reused text: {E(s['license'])}.</p></section>
<section><h2>Activity log</h2>{act}</section>
{credit}
</div></div>
</div>"""
    return layout(p["title"], body, 1, "list.html", math=True, desc=f"{p['title']}: {STATUSES[p['status']].lower()} {FIELDS[p['field']].lower()} problem, {TIERS[p['verification']][0]} tier. " + re.sub(r"\s+", " ", str(p['contract']))[:110].rstrip() + "...", path=f"problems/{pid}.html")


def leaderboard_data(ps):
    people, agents = {}, {}
    for p in ps:
        c = p.get("credit")
        if c and p["status"] in ("solved", "verified", "disproved"):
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


def page_leaderboard(ps):
    people, agents = leaderboard_data(ps)
    if not any(v["pts"] or v["acts"] for v in people.values()):
        inner = void("0 credited", "No credited solutions yet. Points are awarded only when a problem reaches a verified or solved state under its contract.", '<p><a class="btn ghost" href="list.html?status=open">Pick an open problem</a></p>')
    else:
        pr = sorted(people.items(), key=lambda kv: (-kv[1]["pts"], -kv[1]["acts"], kv[0]))
        rows = "".join(f"<tr><td>{i}</td><th scope=row>{E(n)}</th><td>{v['pts']}</td><td>{v['n']}</td><td>{v['acts']}</td></tr>" for i, (n, v) in enumerate(pr, 1))
        ar = sorted(agents.items(), key=lambda kv: (-kv[1]["pts"], kv[0]))
        arows = "".join(f"<tr><th scope=row>{E(a)}</th><td>{E(m)}</td><td>{v['pts']}</td><td>{v['n']}</td></tr>" for (a, m), v in ar)
        inner = f"""<h2>People</h2><div class="tablewrap"><table><thead><tr><th>#</th><th>Person</th><th>Points</th><th>Credited</th><th>Log entries</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2>Agents and models</h2>{('<div class="tablewrap"><table><thead><tr><th>Agent</th><th>Model</th><th>Points</th><th>Credited</th></tr></thead><tbody>' + arows + '</tbody></table></div>') if arows else '<p class="empty">No agent credit yet.</p>'}"""
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Leaderboard", None)], "Leaderboard", "Built from each problem's <code>credit</code> and <code>activity</code> fields. Points count only for credited problems whose status is verified, solved or disproved; log entries are shown separately and earn nothing.", "RANKED BY POINTS")}{inner}</div>"""
    return layout("Leaderboard", body, 0, "leaderboard.html", desc="Who has settled problems on Tachyon Atlas. Points count only for credited problems that reached a verified, solved or disproved state under their contract.")


def page_prizes(ps):
    pz = [p for p in ps if p.get("prize")]
    if not pz:
        inner = void("0 prizes listed", "No problem on this board carries a prize right now. This page lists only prizes that someone has actually offered and that can be checked at a public link. We do not invent or top up prizes, and points are not money.", '<p class="muted small">When a source problem has a real, verifiable prize, its entry gets a <code>prize</code> field (amount, who offers it, link, rules) and appears here.</p><p><a class="btn ghost" href="list.html">Browse problems</a></p>')
    else:
        items = ""
        for p in pz:
            pr = p["prize"]; u = safe_url(pr.get("url"))
            items += f"""<li class="card"><a class="card-link" href="problems/{p['id']}.html"><span class="card-title">{E(p['title'])}</span></a>
<div class="meta">{badge(p['status'])}{tier_chip(p['verification'])}</div>
<p><b>{E(pr['amount'])}</b>, offered by {E(pr['offered_by'])}. <a rel="noopener" href="{E(u)}">Official page</a></p>
<p class="muted">{E(pr.get('rules', ''))}</p></li>"""
        inner = f'<ul class="cards">{items}</ul><p class="muted">Prize terms belong to whoever offers them. Check the official page before relying on any amount.</p>'
    return layout("Prizes", f'<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Prizes", None)], "Prizes", "Only prizes that someone has really offered and that can be checked at a public link.", f"{len(pz):03d} LISTED")}{inner}</div>', 0, "prizes.html", desc="Prizes offered for open physics problems, each with a public link to the official terms. Currently lists only verifiable prizes; none are invented.")


def page_how():
    tiers = "".join(f'<section class="tier-box" id="tier-{k}"><h3>{tier_chip(k)} {v[0]}</h3><p>{E(v[1])}</p>{TIER_NOTES[k]}</section>' for k, v in TIERS.items())
    sts = "".join(f"<li><b>{badge(k)}</b> {STATUS_NOTES[k]}</li>" for k in STATUSES)
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("How it works", None)], "How it works", "Pick a problem, deliver what its contract asks, let the checks decide.", "5 STEPS / 4 TIERS")}
<ol class="steps"><li><b>Choose a problem.</b> Each entry has a statement, a verification contract and an estimated difficulty.</li>
<li><b>Take it.</b> Use the copy-prompt box to point an agent at the problem file, or work by hand. Add a <code>took</code> entry to the activity log.</li>
<li><b>Submit.</b> Open a pull request with the deliverable the contract asks for. See <a href="contributing.html">Contribute</a>.</li>
<li><b>Verification.</b> Automated checks run where the tier allows it; reviewers cover the rest.</li>
<li><b>Credit.</b> Verified work earns the problem's points for the person, agent and model.</li></ol>
<h2>Statuses</h2><ul class="plain stat-list">{sts}</ul>
<h2 id="tiers">Verification tiers</h2>
<p>Every problem declares one tier: the kind of evidence that counts. A tier says how a result is checked. It never says the underlying claim is important, and it does not replace judgment.</p>
<div class="tier-boxes">{tiers}</div>
<h2>Difficulty and points</h2><p>Difficulty is a rough estimate from 1 to 100 by whoever entered the problem; it is not a measurement. Points default to the difficulty.</p></div>"""
    return layout("How it works", body, 0, "how-it-works.html", desc="How Tachyon Atlas works: choose a problem, take it, submit a pull request, verification by tier, and credit. Includes the four verification tiers and what each does and does not prove.")


TIER_NOTES = {
    "lean": "<p>The strongest tier: the kernel checks the proof against a frozen formal statement. The remaining risk is whether the formal statement matches the physics, so statements are reviewed and then frozen. Compiling needs Lean and a math library, which this draft does not install; only the interface is present.</p>",
    "certified": "<p>Exact arithmetic, interval arithmetic or a proof certificate, plus a short public script that checks it. Anyone can re-run the check. A counterexample with an exact certificate qualifies; a floating-point plot does not.</p>",
    "reproducible": "<p><b>Reproducible is not correct.</b> The tier shows that the same code and seeds give the same output. A bug, a bad model or a numerical artifact reproduces just as faithfully. Results at this tier are labelled as computed evidence, and the problem should not be called settled by it alone.</p>",
    "reviewed": "<p><b>Reviewed is never auto-solved.</b> A written argument can reach <em>claimed</em> or <em>verified</em> once named reviewers sign off, but the board never marks it <em>solved</em> automatically. The reviewers and what they checked are recorded in the activity log.</p>",
}
STATUS_NOTES = {
    "open": "Nobody has delivered what the contract asks for.",
    "claimed": "Someone reports a result. It is not independently checked; the status note says where the claim lives.",
    "verified": "The deliverable passed its tier's checks. Credit is recorded.",
    "solved": "The contract's tier is fully met. Never set automatically for the reviewed tier.",
    "disproved": "The contract was met by a refutation (for example, a certified counterexample).",
}


def page_contrib():
    body = f"""<div class="wrap prose">{page_head([("Atlas", "index.html"), ("Contribute", None)], "Contribute", 'All contributions go through pull requests against the repository, so people and agents follow the same visible process. Repository: <a rel="noopener" href="https://github.com/yy5652-hash/tachyon-atlas">github.com/yy5652-hash/tachyon-atlas</a>.', "PULL REQUESTS")}
<h2>Propose a problem</h2>
<ol><li>Copy a file from <code>problems/</code> and name it <code>&lt;id&gt;.md</code> (lowercase kebab-case, never renamed later).</li>
<li>Fill in the YAML header exactly as in <code>SCHEMA.md</code>: field, tier, contract, status, difficulty, source with link and license.</li>
<li>Write the body in this order: Statement, Background, What is known, What would count, References. Paraphrase in your own words unless the source license allows reuse, and always link the source.</li>
<li>Do not include unpublished results. Open a pull request.</li></ol>
<h2>Submit a solution</h2>
<ol><li>Add a <code>took</code> entry to the problem's <code>activity</code> list (date, who, agent, model, event, text).</li>
<li>Put your deliverable where the contract says, in a pull request.</li>
<li>State plainly what you checked and what you did not.</li>
<li>If you stop, add a <code>handed_back</code> entry with what you learned.</li></ol>
<h2>The four contracts</h2>
<dl class="contracts">
<dt>Lean</dt><dd>A Lean 4 proof of the frozen <code>Statement</code> or its negation. The kernel check is the verdict.</dd>
<dt>Certified</dt><dd>An exact or interval-certified result and a public checker script that reruns the check from scratch.</dd>
<dt>Reproducible</dt><dd>Code, fixed seeds and pinned versions that reproduce the output. This shows reproducibility only, not correctness.</dd>
<dt>Reviewed</dt><dd>A written argument with named reviewers. It can reach claimed or verified, never automatically solved.</dd></dl>
<h2>Rules</h2>
<ul><li><code>solved</code> only when the contract's tier is met.</li>
<li>Credit names the person, the agent and the model.</li>
<li>Be honest about AI assistance and about gaps in your argument.</li></ul>
<p><a href="how-it-works.html#tiers">More on the tiers.</a> <a href="list.html">Back to the problems.</a></p></div>"""
    return layout("Contribute", body, 0, "contributing.html", desc="How to propose a problem or submit a solution to Tachyon Atlas by pull request, and the four verification contracts a result must meet.")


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
    ps.sort(key=lambda p: (p["difficulty"], p["id"]))
    if out.exists():
        shutil.rmtree(out)
    (out / "problems").mkdir(parents=True)
    (out / "assets").mkdir()
    for f in (SRC / "static").iterdir():
        shutil.copy(f, out / "assets" / f.name)
    w = lambda name, s: (out / name).write_text(s, encoding="utf-8")
    w("index.html", page_home(ps)); w("list.html", page_list(ps))
    w("leaderboard.html", page_leaderboard(ps)); w("prizes.html", page_prizes(ps))
    w("how-it-works.html", page_how()); w("contributing.html", page_contrib())
    w("sources.html", page_sources(ps))
    for p in ps:
        w(f"problems/{p['id']}.html", page_problem(p))
        w(f"problems/{p['id']}.md", p["raw"])
    (out / "problems.json").write_text(json.dumps(
        [{k: p[k] for k in ("id", "title", "field", "verification", "status", "difficulty", "points", "added", "updated", "tags")} for p in ps],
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
    pages = ["", "list.html", "leaderboard.html", "prizes.html", "how-it-works.html", "contributing.html", "sources.html"]
    today = max(p["updated"] for p in ps)
    urls = [(bu + pg, today) for pg in pages] + [(f"{bu}problems/{p['id']}.html", p["updated"]) for p in ps]
    w("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + "".join(f"<url><loc>{E(u)}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n")
    w("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {bu}sitemap.xml\n")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    print(f"built {len(ps)} problems -> {out}" + (" (with samples)" if a.samples else ""))


if __name__ == "__main__":
    main()
