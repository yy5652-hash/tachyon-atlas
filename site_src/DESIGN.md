# Design direction: 02 TOPOLOGY

Clean sans-serif, laser / holographic ripple material, a scroll-driven vortex as the single signature motion, cool colour. One style for the whole site; nothing here is copied from another site (layout, wording and artwork are original: system fonts, inline SVG icons, our own GLSL shader and generated star tiles).

## Principles
1. **Restraint.** One signature motion (the vortex in the home hero). Everything else is short (<= 600 ms), subtle and purposeful.
2. **Content first.** Motion never hides content, never delays reading or clicks. Hidden "before reveal" states exist only when JS and motion are both on, and a CSS timer reveals everything after 3 s even if the script fails.
3. **Honest labelling.** Status and tier are always shown as text plus a shape/icon, never colour alone.
4. **Works without JS.** Pages render fully; filtering, counters, reveals, smooth scroll and WebGL are enhancements.

## Type
Inter (variable, Google Fonts, `display=swap`) then Helvetica Neue / system UI, with PingFang SC / Noto Sans SC / Microsoft YaHei for Chinese. Weights: headlines and numerals 700 (hero tracking -0.035em, h2/h3 600-700), body 400 (lede and contract text 500), labels, buttons, nav and badges 500-600. No hairline weights anywhere. Mono for code.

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

## Colour tokens
| Token | Light | Dark "deep space" |
|---|---|---|
| `--bg` | #f2f7fa | #03070d (plus indigo/cyan nebula gradients and two tiled star layers) |
| `--surface` | #ffffff | #0a1520 |
| `--text` | #0a1822 | #e8f3f9 |
| `--muted` | #47606f | #9db6c6 |
| `--line` | #c6d6e0 | #1b3245 |
| `--accent` | #05627d | #62d3f2 |
| `--accent2` | #4a3fc9 | #a69bff |
| `--ok` / `--warn` / `--bad` | #0b6b3a / #7a4a00 / #9b1c31 | #6fdc9c / #f0c470 / #ff8fa3 |

Text/background pairs are at least 4.5:1 (AA); focus ring 3px `--accent2` with 2px offset. `--vx` is the ripple colour as `r,g,b`.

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
GSAP 3.12.5 + ScrollTrigger 3.12.5 (cdnjs, home only), Lenis 1.1.13 (jsDelivr), Three.js 0.159.0 ES-module build (`three.module.min.js`, jsDelivr, loaded by `import('three')` through an import map with SRI, home only, never loaded under reduced motion or on WebGL failure). KaTeX 0.16.9 on problem pages as before.

## Update 2026-11-30
- Vortex shader: thin-film ramp (cyan, violet, magenta, gold) shifting with angle and radius, soft ring glow, per-channel radial offset (chromatic edge, off on phones), faint laser scan line. Light mode uses saturated inks on normal blending; dark mode uses low-alpha premultiplied output (additive look). A hero scrim keeps the headline readable.
- Hero headline tracking -0.038em; one-shot gradient "laser" underline (hidden under reduced motion).
- Tiles, cards, tier cards: conic-gradient border on hover/focus. Difficulty meter uses the same four-colour gradient.
- Page fade: body fade only where cross-document view transitions are unsupported (160 ms); view transition is 150 ms.
- `?motion=reduce` (remembered per tab; `?motion=full` clears) sets `html.rm` and `window.__reduce`; same effect as the OS setting.

## Update 2026-11-30 (v3: less text, stronger type)
- Home copy cut by more than half. Hero: "Physics problems, settled by checks." plus "Pick one. Deliver what its contract asks.", two buttons. Stat tiles are number plus one word; tier cards carry one line each (details on how-it-works.html); steps are three short lines.
- Type system above applies site-wide. Text colours darkened (light) / brightened (dark) for contrast; hero scrim strengthened in both themes.
