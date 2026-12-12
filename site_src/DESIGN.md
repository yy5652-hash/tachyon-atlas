# Design direction: 02 TOPOLOGY

Clean sans-serif, laser / holographic ripple material, a scroll-driven vortex as the single signature motion, cool colour. (v4b: the holographic rings were dropped; the look is now an instrument readout: monochrome, hairlines, square corners.) One style for the whole site; nothing here is copied from another site (layout, wording and artwork are original: system fonts, inline SVG icons, our own GLSL shader and generated star tiles).

## Principles
1. **Restraint.** One signature motion (the vortex in the home hero). Everything else is short (<= 600 ms), subtle and purposeful.
2. **Content first.** Motion never hides content, never delays reading or clicks. Hidden "before reveal" states exist only when JS and motion are both on, and a CSS timer reveals everything after 3 s even if the script fails.
3. **Honest labelling.** Status and tier are always shown as text plus a shape/icon, never colour alone.
4. **Works without JS.** Pages render fully; filtering, counters, reveals, smooth scroll and WebGL are enhancements.

## Type
Inter (variable, self-hosted woff2 from Fontsource, `font-display:swap`; JetBrains Mono likewise) then Helvetica Neue / system UI, with PingFang SC / Noto Sans SC / Microsoft YaHei for Chinese. Weights: headlines and numerals 700 (hero tracking -0.035em, h2/h3 600-700), body 400 (lede and contract text 500), labels, buttons, nav and badges 500-600. No hairline weights anywhere. Mono for code.

| Token | Size | Use |
|---|---|---|
| `--t-xs` | 0.78rem | eyebrows, chips, meta |
| `--t-sm` | 0.9rem | card meta, footers, nav |
| `--t-base` | 1.0625rem (17px) | body, line-height 1.65 |
| `--t-md` | 1.25rem | card titles, lede |
| `--t-lg` | 1.6rem | section titles (h2) |
| `--t-xl` | clamp(1.9rem, 4vw, 2.8rem) | page titles (h1) |
| `--t-hero` | clamp(2.3rem, 7vw, 4.8rem) | home hero, stat numerals |

Eyebrows: uppercase, 0.16em tracking. Numerals: `tabular-nums`.

## Spacing and shape
4-point scale `--s1..--s8` = 4, 8, 12, 16, 24, 32, 48, 80 px. Wrapper max 70rem, 16px gutters (24px from 640px). Radius 14px cards, 999px chips and buttons. Hairlines 1px; no heavy shadows (light) or glow (dark, `rgba(var(--vx), .18)`).

## Colour tokens (v4: no blue text)
Text and links are near-black / near-white ink; the only colour accent is the holographic gradient.
| Token | Light | Dark |
|---|---|---|
| `--bg` | #f4f6f9 | #05070b (plus faint nebula glows and two star layers) |
| `--surface` | #ffffff | #0b0f15 |
| `--text` / `--accent` / `--focus` | #0b0d12 | #f2f4f8 |
| `--muted` | #454c5a | #b4bcc9 |
| `--line` | #cdd3dc | #242b37 |
| `--on-accent` (text on the gradient) | #0b0d12 | #0b0d12 |
| `--hue` (open-status dot only) | #12b5da | #4fd8ff |
| `--holo` (fills, borders, underlines) | cyan #2fd8ff, violet #8b6bff, magenta #ff4fc8, gold #ffc857 | same |
| `--holo-text` (the one hero word) | #7a3fd6, #c0178f, #a35f00 | #c3a8ff, #ff7fd6, #ffc857 |
| `--ok` / `--warn` / `--bad` | #0b6b3a / #7a4a00 / #9b1c31 | #6fdc9c / #f0c470 / #ff8fa3 |

Rules (v4b supersedes the gradient parts): no blue body or link text anywhere; `--holo` is now a single flat accent (cold cyan `--cy` #0791b3, white in dark mode), used only for the hero hairline, the active-nav underline and hover underlines. No glossy gradients, glows or shadows. Radius is 2px everywhere (`--r`), status dots are squares. Primary button is solid ink. HUD/eyebrow/label type is JetBrains Mono. (Older gradient rows above are historical.) Links are ink with a 1.5px underline (gradient underline on hover). The gradient appears only on: primary button fill, active-nav underline, hover underlines, card/tile hover borders, difficulty meter, the hero laser line and one hero word. Status and tier colours are small dots and borders; their labels stay ink. Ink on the gradient and on both backgrounds is at least 4.5:1; focus ring is 3px ink.

## Status and tier language
- **Status** = dot + label, colour from `--st` (open cyan, claimed amber, verified/solved green, disproved rose). Cards get a 3px edge in the status colour.
- **Tier** = icon + label (Lean hexagon-check, Certified seal, Reproducible loop, Reviewed eye) with a one-word kind: machine-checked / machine-checkable / re-runnable / human-reviewed.
- **Difficulty** = thin meter (0-100) plus the number. It is an estimate and is labelled so.

## Motion
- **Vortex (home hero):** Three.js full-screen shader of iridescent rings and spiral arms; twist is driven by hero scroll progress (GSAP ScrollTrigger scrub, eased). Initialised after first paint; paused when off-screen or tab hidden; DPR capped at 2 (1.25 and 0.6 render scale on phones). Falls back to the 2D canvas, then to the static CSS gradient.
- **Reveal:** 16px rise + fade, 600 ms, 60 ms stagger per sibling (max 6), once.
- **Count-up:** 900 ms ease-out on home counters, once.
- **Badge shimmer:** a 700 ms sweep on hover/focus of the card.
- **Contract sheen:** slow iridescent drift plus a pointer-following highlight on the verification-contract panel.
- **Page transition:** cross-document View Transition fade (180 ms) where supported; otherwise a 200 ms fade-in.
- **Smooth scroll:** Lenis on fine-pointer desktops only; native scroll on touch.
- **`prefers-reduced-motion: reduce`:** no WebGL (static gradient), no Lenis, no reveals, no count-up, no transitions; all content visible immediately.

## Layout
Home: hero, at-a-glance tiles, easiest open, hardest, recently updated, tier explainer, browse, steps. List: glass filter bar over a card grid (1/2/3 columns). Problem: title and contract first; from 960px a sticky side panel (status, tier, difficulty, points, dates, prize, copy-prompt) beside the statement.

## Libraries (pinned, SRI)
GSAP 3.12.5 (cdnjs, home only), Lenis 1.1.13 (jsDelivr), KaTeX 0.16.9 on problem pages. No WebGL or Three.js.

## Update 2026-11-30
- Vortex shader: thin-film ramp (cyan, violet, magenta, gold) shifting with angle and radius, soft ring glow, per-channel radial offset (chromatic edge, off on phones), faint laser scan line. Light mode uses saturated inks on normal blending; dark mode uses low-alpha premultiplied output (additive look). A hero scrim keeps the headline readable.
- Hero headline tracking -0.038em; one-shot gradient "laser" underline (hidden under reduced motion).
- Tiles, cards, tier cards: conic-gradient border on hover/focus. Difficulty meter uses the same four-colour gradient.
- Page fade: body fade only where cross-document view transitions are unsupported (160 ms); view transition is 150 ms.
- `?motion=reduce` (remembered per tab; `?motion=full` clears) sets `html.rm` and `window.__reduce`; same effect as the OS setting.

## Update 2026-11-30 (v3: less text, stronger type)
- Home copy cut by more than half. Hero: "Physics problems, settled by checks." plus "Pick one. Deliver what its contract asks.", two buttons. Stat tiles are number plus one word; tier cards carry one line each (details on how-it-works.html); steps are three short lines.
- Type system above applies site-wide. Text colours darkened (light) / brightened (dark) for contrast; hero scrim strengthened in both themes.

## Update 2026-11-30 (v4: ink type, opening sequence)
- Colour system above replaces the cyan/violet text colours.
- **Intro (home, once per session, 1.9 s):** an inline script adds `html.intro` only when motion is on and `sessionStorage.ta_intro` is unset. GSAP timeline: eyebrow, headline words rise from blur with a brightness flash (90 ms stagger), the holo word sweeps its gradient, then lede and buttons fade up. In parallel the shader uniform `uIg` runs 0 to 1: the whole figure starts collapsed as a bright point (twist 0.9 rad), a laser flash and horizontal streak, a chromatic shockwave ring and radial tachyon streaks (72, or 26 on phones), then settles into the scroll state. Click, key, wheel, touch or scroll jumps to the end state; a 3 s wall-clock guard does the same. Nothing is ever disabled (links work throughout); CSS reveals everything after 1.4 s if JS stalls; no JS or reduced motion: no intro, final state. `?intro=0` skips it.

## Update 2026-11-30 (v4b: event display, no rings)
- The WebGL vortex, Three.js, the import map and the 2D vortex fallback are removed. The home hero is `#ev`, a Canvas 2D "particle detector event display" (home.js): a fine 32px grid, axes with ticks through one collision vertex, 16 tracks (about 60% near-straight high-momentum, the rest gently curved) with hit ticks, radial calorimeter tick marks (dashes, not a ring), deposit bars, and mono labels (EVT 0040, TRK nn p GeV, V0 coordinates, B, scale). Deterministic (seeded), devicePixelRatio-aware, 1px hairlines; faded under the headline column (top fade on narrow screens).
- Intro (1.5 s, once per session): vertex flash (cross, accent), tracks advance at constant speed with a bright head, hits and calorimeter ticks appear, labels type in, while the headline words rise and lede/buttons fade up. Then the scene is still. Skip on click/key/wheel/touch/scroll; 2.5 s guard; `?intro=0` skips; reduced motion draws the finished scene once, no parallax. Only motion after the intro: a very slow scroll parallax (6%).
- Libraries on home: GSAP only (ScrollTrigger and Three.js no longer loaded).

## Update 2026-11-30 (v5: light through a gravitational field)
- The detector display is replaced by `#ev` in home.js: Canvas 2D, precomputed once (seeded), devicePixelRatio-aware, redrawn only on resize, scroll or pointer. The hero is always night-sky dark (`#05070b`), also in the light theme; `.hero` re-declares the dark tokens, so headline, lede (near-white, AA) and buttons use the dark-mode styles (primary solid near-white with dark text, secondary outlined near-white with near-white text).
- Stars: power-law magnitudes (N(<m) ~ 10^(0.6 m)), colours from blackbody temperature 3,000-30,000 K (sRGB fit), 1 px cores (2 px if brightest), a tiny diffraction cross on the 7 brightest (3 on phones), a Milky-Way-like band of dim 1 px points, no blur. Phones draw fewer stars and rays.
- One compact mass, slightly right of centre (below the text on phones): a small black disk with a thin photon-sphere hairline (1.5 r_s). Thin point-mass lens, beta = theta - thetaE^2/theta: both images are drawn, with thetaE = 1.2 arcsec shown in the annotations; extended background sources near the lens become short tangential arcs (surface brightness conserved), point stars are displaced. Eight-or-so faint dashed equipotential hairlines.
- Rays: sparse thin straight hairlines in one cold accent at low opacity, starting after the text column (fade-in ramp) and bent by the weak-field profile alpha/2 (1 + s/sqrt(s^2+b^2)), alpha ~ 4GM/(c^2 b) exaggerated. None sit behind the buttons.
- Mono annotations (JetBrains Mono): theta_E, alpha = 4GM/c2b, z = 0.83, scale bar; phones keep theta_E and the bar. Decorative, not a real observation.
- Intro 1.5 s, once per session, skippable: stars fade in by magnitude, rays draw left to right and bend, annotations type in; then still. `?intro=0` skips. Reduced motion: finished scene, no parallax. Parallax between star layers at most 6 px (scroll and fine pointer).

## Update 2026-11-30 (v6: calm sky, one page)
- Feedback fixed: too many dirty stars, always-dark hero clashing with the light page, messy rays. The hero now follows the theme; the v5 forced dark tokens on `.hero` are removed (headline, lede, buttons use the page tokens again).
- Stars: dust and Milky-Way band removed. 60-110 (desktop) or 30-48 (phone) crisp round stars placed by Poisson-disk dart throwing (no clumps), power-law magnitudes, subtle blackbody tint, 5 (3 on phones) bright ones with a tiny diffraction cross. No noise.
- Rays: 6 (4 on phones) evenly spaced hairlines from the left, bending smoothly toward the mass with y = b - c f(s), c < b, so order is kept and nothing crosses. At most 2 faint dashed contours (1 on phones), 2-3 short lensed arcs (2 on phones), one solid dot for the mass; no halo or photon ring. Phone mass sits below the buttons, so no ray passes behind text or buttons.
- Dark: canvas is transparent over the page background (same deep-space colour). Light: a star chart on the paper background, ink dots sized by magnitude, graphite hairlines, ink labels. `#ev` has a CSS mask that fades its bottom 30 percent, and the hero border is gone: no seam in either theme.
- Theme switching (toggle, system change) redraws the canvas (MutationObserver on `data-theme`/class, matchMedia listener).
- Annotations: three mono labels on one right margin (two on phones, low, mostly faded). Intro, stillness, parallax (at most 6 px), dpr crispness and reduced-motion behaviour unchanged.

## Update 2026-11-30 (v7: cinematic opening, then the v6 scene)
- The final scene is unchanged (v6, still after the intro). New opening in home.js, Canvas 2D on a fixed full-viewport overlay (`z-index:30`, below the nav, `pointer-events:none`), own rAF timeline, devicePixelRatio-aware (cap 2, 1.5 on phones). Total 2.2 s to the cut plus a 0.4 s text stagger.
- 0-1.25 s fly-in: 240 (90 on phones) perspective streaks from a vanishing point at (47%, 45%); screen = V + k r / z, brightness ~ 1/z, speed eases in then decelerates (streak length ~ speed, dots at rest); one bright tachyon streak flies straight at the camera (z 1.7 to 0.03) and leaves off-screen. Hairlines only, no glow.
- 0.95-2.2 s aperture: a thin circle (120 ticks, second inner ring, crosshair with axis ticks, mono labels f/8, FOV 0.42 deg, RA/DEC) appears at the vanishing point and zooms exponentially with ease-in-out cubic until it passes the viewport corners. The final scene is redrawn as vectors (draw(t, ctx, matrix)) at 1.0 to 1.3x magnification inside a circular clip; outside stays page background (night / paper).
- 2.2 s hard cut (overlay removed in one frame) to the v6 scene at normal framing; eyebrow, headline words, lede, buttons stagger in within 0.4 s (GSAP, text only). Then everything is still.
- Rules: once per session (`ta_intro`); `?intro=0` off; `?intro=1` forces; `?introT=SEC` renders one static frame (screenshots; adds `html.intro-static`); reduced motion / `?motion=reduce`: no intro. Click, key, wheel, touch or scroll ends it instantly. Text stays in the DOM and clickable (opacity only); CSS reveals text and canvas after 2.6 s if JS stalls; a 2.6 s timer and a try/catch also end the intro. No JS: final state. Dark: white streaks on night; light: ink streaks and ink reticle on paper. Not started if the page loads scrolled.

## Update 2026-11-30 (v8: inner pages, SEO, performance, a11y)
- Inner pages share one header (`page_head`: mono breadcrumb, coordinates tag, H1, lede), hairline cards and tables, numbered `h2` sections on prose pages, intentional empty states (`void`: crosshair, mono label, one sentence).
- List: segmented controls for status and tier (buttons with `aria-pressed`), field and sort selects, "Showing N of M", clear-filters button, URL kept in sync. Problem page order: statement, contract readout (tier, evidence, status), the rest of the body, numbered references, activity log; facts and agent prompt in the sticky side column (after the contract on phones).
- Phones: hero labels removed, 44 intro streaks (180 on desktop), canvas dpr cap 1.25 for the intro.
- SEO: meta description per page, canonical, Open Graph and Twitter large-image tags, `assets/og-image.png` (1200x630), favicon SVG + 32/180 PNG, sitemap.xml, robots.txt, 404.html (root-relative links under the base path). Brand PNGs come from `site_src/make_assets.py` (Pillow, outputs committed in `static/`; the build does not need Pillow).
- Performance and a11y: fonts and KaTeX CSS load without blocking render, metric-matched fallback fonts, preconnects, hero height reserved; removed Lenis, ScrollTrigger, stars SVGs, holographic and conic CSS, contract sheen. `main` is the skip-link target; focus-visible outlines; reduced motion unchanged.

## Update 2026-12-01 (v9: three labels, agent protocol, governance)
- Status is three dimensions: `problem_status` (badge), `verification_required` (chip showing the requirement, e.g. "Lean proof required", and the achievement label only once `verified_by` is not none) and `verified_by` (text). No "Machine-checked"/"Human-reviewed" wording anywhere.
- Home: same hero scene; headline, one line, two buttons ("Browse problems", "Connect your agent"), then a three-card strip (what it is / what you can do / why trust it) that overlaps the hero bottom like the stat tiles. Footer: "Public alpha — results are subject to independent verification."
- New pages in the same instrument style (mono crumbs, hairline cards, numbered h2s, `void` empty state): connect.html (boxed one-line prompt, copy button, per-tool notes), programs.html (3 groups of cards, task-type table), records.html (table, empty state "No verified results yet"). how-it-works gains the three-labels section, a "What each method can and cannot claim" table and a governance section.
- Problem page: contract readout shows Required / Verified by / Status; sidebar adds protocol line and Claim / Submit / Release buttons (prefilled GitHub issue forms); Submissions list above the activity log.
- Status colours: open and improved cyan; claimed_resolved and disputed amber; resolved green; disproved rose. Nav now has nine items and wraps to two rows at desktop width.

## Update 2026-12-09 (cookie consent)
- Bottom banner (surface, hairline, 2px radius, mono eyebrow): Reject all and Accept all are identical solid ink buttons, Customize is ghost. Settings is a native `<dialog>` with one switch (Preferences: theme across visits); nothing pre-ticked. Footer has "Cookie settings" and "Cookie policy" (cookies.html). Choice in cookie `ta_consent` (180 days); Global Privacy Control = Reject all. Other scripts: `TAConsent.has('preferences')` or the `ta:consent` event. Fonts are self-hosted, so no third-party font requests.

## Update 2026-12-11 (field pages, math and mobile consent)
- Field pages reuse the catalog cards. Status markers use cyan or theme ink: solid dots for open, improved and resolved, rings for claimed resolved and disputed, and a muted square for disproved. Every badge retains its text label.
- KaTeX is self-hosted (pre-rendered at build time with Node). GSAP is not loaded anywhere. Formula pages load the KaTeX stylesheet normally so pre-rendered math is styled at first paint. Browser rendering is the fallback when Node cannot render the batch.
- At 480px and below, the cookie banner keeps Reject all and Accept all in equal columns, with a text-style Customize control below them. The banner scrolls if it would exceed 40% of the viewport height.
