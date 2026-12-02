# SUPNUM aesthetic directions

Pick **one** direction for a build and state it in the commit. Do not mix them.

## 1. Ops console (current default)

- Dark navy (`--bg #06101c`), teal accent (`--accent #39d6c3`), blue secondary.
- Dense data, mono labels, thin dividers, soft glow only behind the hero.
- Type: system sans for UI, mono for identifiers and timestamps.
- Motion: pulse on live status, 150–250 ms hover transitions.
- Feels like: a mission control room at 3 a.m.

Use for: the command dashboard, workers, operations, approvals.

## 2. Editorial

- Light warm paper (`#f7f3ec`), near-black ink (`#14110f`), one accent.
- Large serif display (e.g. Fraunces/Source Serif) + clean sans body.
- Generous whitespace, asymmetry, rules instead of cards.
- Motion: almost none; typographic reveals only.

Use for: reports, landing pages, the Canvas student brief.

## 3. Industrial brutalist

- Off-white/black, 2 px borders, hard shadows, no radius.
- Uppercase condensed labels, tabular numbers, visible grid.
- One signal color (orange or acid green) used sparingly.
- Motion: snap, no easing; hover inverts.

Use for: a bold demo landing page or a “system status” wall.

## Component recipes

| Need | Do | Don't |
|---|---|---|
| Hero | One strong statement + one live signal + one action | Three equal cards with emoji |
| Metrics | 3–5 numbers, tabular, labeled, one accent | A wall of 12 identical cards |
| Table | Zebra-free, thin rules, sticky header, mono numbers | Heavy borders everywhere |
| Empty state | Explain why + one next action | A sad face and “no data” |
| Error | What failed, what to do, retry | Silent skeleton forever |
| Loading | Named skeleton, no fake numbers | Spinner on a blank page |

## Anti-slop checklist (run before `npm run visual:qa`)

- [ ] One accent color, used for meaning, not decoration.
- [ ] One display + one body font; hierarchy is obvious at a glance.
- [ ] No purple→blue gradient unless the direction explicitly calls for it.
- [ ] No three-equal-card hero; the layout has a point of view.
- [ ] Every number is real or `Unknown`; no placeholder metrics.
- [ ] Contrast passes AA; focus rings visible; tab order sane.
- [ ] Mobile at 390 px has no horizontal scroll and no clipped actions.
- [ ] Reduced-motion users get a static, complete page.
