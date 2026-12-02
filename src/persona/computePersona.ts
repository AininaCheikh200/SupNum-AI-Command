import type { Audience, Energy, Level, Persona, Product } from '../types'

const clamp = (value: number, min = 0, max = 100) => Math.min(max, Math.max(min, value))

const TECHNICAL_TAGS = ['technique', 'expert', 'endurance', 'tout-terrain', 'aventure', 'haute montagne', 'compétition']

export function technicalityOf(product: Product): number {
  const specScore = Math.min(1, product.specs.length / 9) * 42
  const numericSpecs = product.specs.filter((spec) => spec.numeric !== undefined).length
  const numericScore = product.specs.length === 0 ? 0 : (numericSpecs / product.specs.length) * 18
  const priceScore = Math.min(1, product.price / 1500) * 25
  const tagScore = Math.min(15, product.tags.filter((tag) => TECHNICAL_TAGS.includes(tag)).length * 6)
  return Math.round(clamp(specScore + numericScore + priceScore + tagScore))
}

export function audienceFor(hint: Audience, level?: Level): Audience {
  if (!level) return hint
  if (level === 'debutant') return hint === 'kid' ? 'kid' : 'beginner'
  if (level === 'sportif') return hint === 'kid' ? 'kid' : 'sportif'
  return 'expert'
}

export function energyOf(product: Product, audience: Audience): Energy {
  if (audience === 'kid') return 'ludique'
  if (audience === 'expert') return 'serieux'
  if (product.usage.intensity === 'intense') return 'dynamique'
  return 'calme'
}

export function computePersona(product: Product, level?: Level): Persona {
  const base = technicalityOf(product)
  const technicality =
    level === 'debutant' ? Math.min(base, 34) : level === 'sportif' ? clamp(base, 35, 68) : level === 'expert' ? Math.max(base, 70) : base

  const audience = audienceFor(product.audienceHint, level)
  const energy = energyOf(product, audience)
  const depth: 1 | 2 | 3 = level === 'debutant' ? 1 : level === 'expert' ? 3 : level === 'sportif' ? 2 : technicality >= 65 ? 3 : technicality >= 40 ? 2 : 1
  const layout = technicality >= 65 ? 'cockpit' : audience === 'kid' || technicality < 40 ? 'cocon' : 'atelier'

  return {
    technicality,
    audience,
    environment: product.usage.environment,
    energy,
    hue: product.illustration.hue,
    level: level ?? 'sportif',
    depth,
    layout,
    mood: layout === 'cockpit' ? 'dark' : 'light',
  }
}
