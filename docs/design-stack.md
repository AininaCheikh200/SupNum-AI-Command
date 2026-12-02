# Design & frontend stack — taste over slop

**Verified against the live OpenRouter catalog on 2026-12-02.** Some model IDs
circulating online do **not** exist or are **not free**; this page only lists
what the catalog actually has.

## 1. Models for design work

| Model | Catalog ID | Price | Why |
|---|---|---|---|
| Gemma 4 31B | `google/gemma-4-31b-it:free` | **free** | Vision + 262k context; critique screenshots, design systems |
| Gemma 4 26B A4B | `google/gemma-4-26b-a4b-it:free` | **free** | Faster free vision fallback |
| Nemotron 3 Ultra 550B | `nvidia/nemotron-3-ultra-550b-a55b:free` | **free** | 1M context; hold an entire design system in the prompt |
| Qwen3.8 27B | `qwen/qwen3.8-27b` | **paid, cheap** ($0.06/$1.96 per 1M) | Strong React/JSX coding; 1M context |
| Qwen3 Coder Flash | `qwen/qwen3-coder-flash` | paid, cheap | Fast code edits |
| Inkling | `thinkingmachines/inkling` | paid ($1/M prompt) | Planning/multimodal; not free |
| Free router | `openrouter/free` | **free** | Fallback that picks any free model |

> The IDs `qwen/qwen3.8-27b:free`, `cohere/north-mini-code:free` and
> `thinkingmachines/inkling:free` do **not** exist in the catalog. Do not put
> them in configs. Verify any new ID with `GET https://openrouter.ai/api/v1/models`.

### Routing policy for design

| Job | Alias | Why |
|---|---|---|
| Design spec / information architecture | `reasoning-strong` (Nemotron Ultra free) | Holds the whole system in 1M ctx |
| React/Tailwind implementation | `design-code` (Qwen3.8 27B → Qwen Coder Flash → Gemma free) | Best code quality per dollar |
| Visual critique of screenshots | `vision-design` (Gemma 4 31B/26B free) | Multimodal, free |
| Fallback when quota hits | `openrouter/free` | Never stall |

## 2. Taste skills & anti-slop

- **`Leonxlnx/taste-skill`** — art-direction rules + a headless Chromium finish
  gate (`check.mjs`) that blocks on contrast, spacing and empty gaps. Install
  with `npx skills add Leonxlnx/taste-skill` (external; verify it runs).
- **`Leonxlnx/taste-skill-classics`** — opt-in profiles (`minimalist-ui`,
  `industrial-brutalist-ui`, `high-end-visual-design`).
- **CodeTaste-Pro / DesignTaste-by-Oasis** — zero-dependency CLI rulesets for
  typography hierarchy, spacing scales and dark-mode contrast.
- **SUPNUM equivalent** (already in this repo): `apps/command-ui/AGENTS.md`
  design rules + `design-system/AESTHETIC.md` + `npm run visual:qa`.

Do not install a taste skill that rewrites the whole app on competition eve.
Use it as a ruleset, keep the current CSS token system.

## 3. UI registries (copy-in, not opaque packages)

| Registry | What it gives | Use |
|---|---|---|
| **shadcn/ui** | Accessible primitives copied into the repo | Foundation (already configured) |
| **Base UI / Radix** | Unstyled accessible primitives | Under shadcn |
| **Cult UI** | Motion-rich hero/feature components | Landing/demo |
| **Magic UI / Aceternity** | 150+ animated sections (bento, beams, marquee) | Marketing pages |
| **Dither UI / ObsidianUI** | Anti-generic textures and micro-interactions | Distinctive accents |
| **Kibo UI / Skiper UI** | Kanban, Gantt, full-page sections | Product UI |
| **AffectUI / Beautiful UI** | AI-agent patterns (reasoning steps, tool cards) | Agent dashboard |

Rule: prefer copy-in source so the agent can read and edit it. Avoid a new npm
component dependency during the event.

## 4. Motion

| Library | Use for |
|---|---|
| **Motion** (`motion.dev`) | React transitions, layout animations, gestures |
| **GSAP** | Scroll narratives, pinned sections, SVG morphing |
| **React Bits / Spell UI** | Prebuilt text reveals, shimmer, animated backgrounds |
| **AutoAnimate** | One-line list/accordion/filter animations |
| **Lenis** | Smooth scrolling (agency feel) |

Motion policy: micro-interactions with CSS; Motion/GSAP only for meaningful
sequences; always honor `prefers-reduced-motion`.

## 5. The finish gate

`npm run visual:qa` (in `apps/command-ui`):

- renders `/`, `/operations`, `/tasks`, `/workers`, `/approvals`, `/models`,
  `/hub` at **1440×900** and **390×844**;
- saves full-page screenshots to `artifacts/visual-qa/`;
- fails on console errors, horizontal overflow > 2 px, or an empty page.

Run it after `npm run build && npm run start`. A UI task is not done until it
passes. This is our deterministic “taste” gate; pair it with the vision model for
subjective critique.

## 6. Agent setup (what to tell the agent)

```text
You are the design/frontend agent.
1. Read apps/command-ui/AGENTS.md and design-system/AESTHETIC.md.
2. Choose one direction; state it.
3. Use the design-code alias for React/Tailwind; vision-design for screenshot
   critique; reasoning-strong for the spec; openrouter/free as fallback.
4. Prefer copy-in registries (shadcn/Cult/Magic); do not add opaque packages.
5. Use CSS tokens; no ad-hoc colors; no generic purple gradients.
6. Run npm run visual:qa; fix every failure; then ask vision-design to critique
   the screenshots and list 3 concrete improvements.
```

## 7. Install commands (with fallbacks)

```bash
# shadcn (already configured)
npx shadcn@latest add button card dialog table tabs

# motion (only if a new component needs it)
npm install motion
# scroll narratives
npm install gsap
# one-line list animations
npm install @formkit/auto-animate
# smooth scroll
npm install lenis

# taste skill (optional, external)
npx skills add Leonxlnx/taste-skill
```

If any install fails, do not block the build: skip it and use the existing CSS
animations. The visual gate still applies.
