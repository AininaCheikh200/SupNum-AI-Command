import { fr } from '../i18n/fr'
import type { Persona, Product, Voice } from '../types'

/** La voix ne dépend jamais de l'id : uniquement de l'énergie et de la profondeur. */
export function buildVoice(product: Product, persona: Persona): Voice {
  const tone = persona.energy
  const index = Math.min(2, Math.max(0, persona.depth - 1))
  return {
    headline: fr.voice.headline[tone](product.name),
    tagline: fr.voice.tagline[tone],
    cta: fr.voice.cta[tone],
    labels: {
      specs: fr.voice.labels.specs[index] ?? fr.voice.labels.specs[1],
      modules: fr.voice.labels.modules[index] ?? fr.voice.labels.modules[1],
      usage: fr.voice.labels.usage[index] ?? fr.voice.labels.usage[1],
      audience: fr.voice.labels.audience[index] ?? fr.voice.labels.audience[1],
      price: fr.voice.labels.price[index] ?? fr.voice.labels.price[1],
    },
    depthNote: fr.voice.depthNote[index] ?? fr.voice.depthNote[1],
  }
}

/** Résumé lisible, tronqué selon la profondeur choisie. */
export function summaryFor(product: Product, persona: Persona): string {
  if (persona.depth === 1) return product.shortDescription
  if (persona.depth === 2) return `${product.shortDescription} ${product.longDescription.split('. ')[0]}.`
  return product.longDescription
}
