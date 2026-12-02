#!/usr/bin/env python3
"""Check a built site: internal links/anchors resolve, basic HTML sanity.
Usage: check_site.py [site_dir]
       check_site.py --base http://127.0.0.1:PORT/tachyon-atlas/ [--external]
The --base form crawls a served copy over HTTP from that URL: every same-origin link/asset
(including the import map and root-absolute paths) must stay under the base path and return 200,
and fragments must exist. --external also HEAD-checks cross-origin script/style URLs."""
import json, re, sys
import urllib.request, urllib.error
from urllib.parse import urljoin, urldefrag
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, unquote

args = sys.argv[1:]
BASE = None
if "--base" in args:
    BASE = args[args.index("--base") + 1]
    if not BASE.endswith("/"): BASE += "/"
EXT = "--external" in args
pos = [a for i, a in enumerate(args) if not a.startswith("--") and not (i and args[i-1] == "--base")]
root = Path(pos[0] if pos else Path(__file__).resolve().parent.parent / "site")
import os
PUBPATH = urlparse(os.environ.get("TA_BASE_URL") or json.loads((Path(__file__).parent / "config.json").read_text())["base_url"]).path
VOID = {"meta","link","br","img","input","hr","source"}

class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.links=[]; s.ids=set(); s.stack=[]; s.errs=[]
    def handle_starttag(s, t, a):
        a=dict(a)
        if "id" in a: s.ids.add(a["id"])
        for k in ("href","src"):
            if k in a: s.links.append(a[k])
        if t not in VOID: s.stack.append(t)
    def handle_endtag(s, t):
        if t in VOID: return
        if not s.stack or s.stack[-1]!=t: s.errs.append(f"unbalanced </{t}> (open: {s.stack[-3:]})")
        else: s.stack.pop()


def crawl():
    from urllib.parse import urlparse as up
    origin = "{0.scheme}://{0.netloc}".format(up(BASE)); bpath = up(BASE).path
    seen, todo, errs, ids_of, frags, n = set(), [BASE + "index.html"], [], {}, [], 0
    ext = set()
    def get(u):
        try:
            with urllib.request.urlopen(u, timeout=15) as r: return r.status, r.read(), r.headers.get("content-type", "")
        except urllib.error.HTTPError as e: return e.code, b"", ""
        except Exception as e: return 0, str(e).encode(), ""
    while todo:
        u = todo.pop()
        if u in seen: continue
        seen.add(u)
        st, data, ct = get(u)
        if st != 200: errs.append(f"{st} {u}"); continue
        if "html" not in ct: continue
        txt = data.decode("utf-8"); p = P(); p.feed(txt); p.close()
        ids_of[u] = p.ids
        errs += [f"{u}: {e}" for e in p.errs]
        refs = list(p.links)
        for m in re.finditer(r'<script type="importmap">(.*?)</script>', txt, re.S):
            im = json.loads(m.group(1)); refs += list(im.get("imports", {}).values()) + list(im.get("integrity", {}))
        for l in refs:
            if l.startswith(("data:", "mailto:", "#")) and not l.startswith("#"): continue
            full = urljoin(u, l); base, frag = urldefrag(full)
            if l.startswith("#"): frags.append((u, u, frag)); continue
            if not full.startswith(("http://", "https://")): continue
            if not full.startswith(origin):
                ext.add(base); continue
            n += 1
            if not base.startswith(origin + bpath):
                errs.append(f"{u}: link escapes {bpath}: {l}"); continue
            if frag: frags.append((u, base, frag))
            todo.append(base)
    for src, tgt, fr in frags:
        if tgt in ids_of and fr not in ids_of[tgt]: errs.append(f"{src}: missing anchor {tgt}#{fr}")
    if EXT:
        pub = json.loads((Path(__file__).parent / "config.json").read_text())["base_url"]
        for e in sorted(x for x in ext if not x.startswith(pub)):   # own canonical/OG URLs are not live yet
            try:
                rq = urllib.request.Request(e, method="HEAD", headers={"User-Agent": "check_site"})
                with urllib.request.urlopen(rq, timeout=20) as r: pass
            except Exception as ex: errs.append(f"external {e}: {ex}")
    print(f"{len(seen)} URLs fetched under {BASE}, {n} internal refs, {len(ext)} external refs{' (checked)' if EXT else ''}")
    print("\n".join(errs) if errs else "OK: every internal link resolves under the base path")
    sys.exit(1 if errs else 0)

if BASE: crawl()
pages={}; errs=[]
for f in root.rglob("*.html"):
    p=P(); p.feed(f.read_text(encoding="utf-8")); p.close()
    if p.stack: p.errs.append(f"unclosed {p.stack}")
    errs += [f"{f.relative_to(root)}: {e}" for e in p.errs]
    pages[f]=p
n=0
for f,p in pages.items():
    for l in p.links:
        u=urlparse(l)
        if u.scheme in ("http","https","mailto","data"): continue
        n+=1
        if u.path.startswith(PUBPATH):      # root-relative link under the public base path (404.html)
            target = (root/unquote(u.path[len(PUBPATH):])).resolve()
        else:
            target = f if not u.path else (f.parent/unquote(u.path)).resolve()
        if not target.exists(): errs.append(f"{f.relative_to(root)}: broken link {l}"); continue
        if u.fragment and target.suffix==".html":
            ids = pages[target].ids if target in pages else P().ids
            tp = next((pp for k,pp in pages.items() if k.resolve()==target), None)
            if tp and u.fragment not in tp.ids: errs.append(f"{f.relative_to(root)}: missing anchor {l}")
print(f"{len(pages)} pages, {n} internal refs checked")
print("\n".join(errs) if errs else "OK: no broken internal links, tags balanced")
sys.exit(1 if errs else 0)
