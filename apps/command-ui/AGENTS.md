<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->

## Design taste rules (SUPNUM)

Read this before styling anything.

- **One system.** Every color, space, radius and type size comes from
  `app/globals.css` tokens or `design-system/tokens.json`. No ad-hoc hex codes.
- **No AI slop.** Forbidden: generic purple→blue gradients, random glassmorphism,
  three equal feature cards with emoji icons, unstyled placeholder boxes, and
  stock “hero + cards + footer” layouts with no point of view.
- **Art direction.** Pick a deliberate direction from
  `design-system/AESTHETIC.md` (e.g. “ops-console”, “editorial”, “brutalist”)
  before writing components. State it in the PR/commit.
- **Type.** One display face + one body face max. Enforce a clear hierarchy
  (display / h2 / body / label / mono). No font-weight soup.
- **Motion.** Use CSS transitions for micro-interactions; use Motion/GSAP only
  for meaningful sequences. Respect `prefers-reduced-motion`.
- **Accessibility.** WCAG AA contrast, visible focus, 44px touch targets,
  keyboard-operable dialogs.
- **Finish gate.** Run `npm run visual:qa` against a running build. It screenshots
  desktop (1440) and mobile (390), and fails on console errors or horizontal
  overflow. Do not call a UI task done without it.
- **Registries.** Prefer copy-in components (shadcn/ui, Cult UI, Magic UI,
  Aceternity) over opaque packages so the agent can read and edit the source.
- **Forbidden shortcuts.** Do not fake data, hide errors behind skeletons, or
  ship screenshots of an unstyled page as “done”.
