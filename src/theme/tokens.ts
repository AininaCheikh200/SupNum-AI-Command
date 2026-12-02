import type { DesignTokens, Persona } from '../types'
import { contrastRatio, hslToHex, readableOn } from './contrast'

/**
 * Choisit une teinte d'accent qui atteint 4,5:1 avec du texte blanc ou noir.
 * On assombrit (thème clair) ou éclaircit (thème sombre) par pas de 2 %.
 */
function accessibleAccent(hue: number, dark: boolean): string {
  const start = dark ? 64 : 34
  const step = dark ? 2 : -2
  for (let lightness = start; dark ? lightness <= 84 : lightness >= 16; lightness += step) {
    const candidate = hslToHex(hue, 72, lightness)
    const best = Math.max(contrastRatio(candidate, '#ffffff'), contrastRatio(candidate, '#111111'))
    if (best >= 4.5) return candidate
  }
  return dark ? '#f2f2f2' : '#1a1a1a'
}

/**
 * Traduit une persona en jetons de design. Aucune couleur n'est liée à un id de
 * produit : tout dérive de la teinte, de l'audience et du niveau technique.
 */
export function buildTokens(persona: Persona): DesignTokens {
  const hue = persona.hue
  const dark = persona.mood === 'dark'

  const bg = dark ? hslToHex(hue, 18, 8) : persona.layout === 'cocon' ? hslToHex(hue, 42, 97) : hslToHex(hue, 18, 98)
  const surface = dark ? hslToHex(hue, 16, 13) : '#ffffff'
  const text = dark ? hslToHex(hue, 20, 94) : hslToHex(hue, 26, 13)
  const muted = dark ? hslToHex(hue, 14, 72) : hslToHex(hue, 14, 33)
  const accent = accessibleAccent(hue, dark)
  const border = dark ? hslToHex(hue, 16, 26) : hslToHex(hue, 22, 86)

  const cocon = persona.layout === 'cocon'
  const cockpit = persona.layout === 'cockpit'

  return {
    bg,
    surface,
    text,
    muted,
    accent,
    accentContrast: readableOn(accent),
    border,
    radius: cocon ? '28px' : cockpit ? '4px' : '14px',
    fontHeading: cockpit ? "'IBM Plex Mono', ui-monospace, monospace" : cocon ? "'Trebuchet MS', 'Segoe UI', sans-serif" : "'Georgia', 'Times New Roman', serif",
    fontBody: "'Segoe UI', system-ui, -apple-system, sans-serif",
    fontMono: "'IBM Plex Mono', ui-monospace, monospace",
    scale: cocon ? '1.08' : cockpit ? '0.92' : '1',
    weightHeading: cocon ? 700 : cockpit ? 600 : 700,
    tracking: cockpit ? '-0.02em' : cocon ? '0.01em' : '0',
    leading: cocon ? '1.65' : cockpit ? '1.35' : '1.55',
    space: cocon ? '1.4rem' : cockpit ? '0.65rem' : '1rem',
    shadow: cocon ? '0 18px 40px -24px rgb(0 0 0 / 0.45)' : cockpit ? 'none' : '0 10px 28px -22px rgb(0 0 0 / 0.5)',
    motion: persona.depth === 1 ? '520ms' : persona.depth === 3 ? '260ms' : '380ms',
    mood: persona.mood,
    layout: persona.layout,
  }
}

export function tokensToCss(tokens: DesignTokens): Record<string, string> {
  return {
    '--bg': tokens.bg,
    '--surface': tokens.surface,
    '--text': tokens.text,
    '--muted': tokens.muted,
    '--accent': tokens.accent,
    '--accent-contrast': tokens.accentContrast,
    '--border': tokens.border,
    '--radius': tokens.radius,
    '--font-heading': tokens.fontHeading,
    '--font-body': tokens.fontBody,
    '--font-mono': tokens.fontMono,
    '--scale': tokens.scale,
    '--weight-heading': String(tokens.weightHeading),
    '--tracking': tokens.tracking,
    '--leading': tokens.leading,
    '--space': tokens.space,
    '--shadow': tokens.shadow,
    '--motion': tokens.motion,
  }
}
