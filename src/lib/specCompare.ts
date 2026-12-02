import type { Product } from '../types'

export interface CompareRow {
  label: string
  value: number
  baseline: number
  deltaPct: number
}

/** Références de démonstration par catégorie (pas des données officielles). */
const BASELINES: Record<string, Record<string, number>> = {
  'vélo': { Poids: 11.5, Pneus: 35, 'Poids max. cycliste': 110 },
  chaussettes: { 'Amorti talon': 3, 'Hauteur de tige': 7 },
  ballon: { Poids: 300, Diamètre: 21 },
  tente: { Poids: 5.5, Imperméabilité: 1500 },
  kayak: { Poids: 15, 'Charge max.': 100 },
}

export function compareToBaseline(product: Product): CompareRow[] {
  const baseline = BASELINES[product.category] ?? {}
  return product.specs.flatMap((spec) => {
    const value = spec.numeric
    if (value === undefined) return []
    const reference = baseline[spec.label]
    if (reference === undefined || reference === 0) return []
    return [
      {
        label: spec.label,
        value,
        baseline: reference,
        deltaPct: Math.round(((value - reference) / reference) * 100),
      },
    ]
  })
}
