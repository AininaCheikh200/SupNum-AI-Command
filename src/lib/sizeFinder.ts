import { assertRange } from './validate'

export type FootShape = 'etroit' | 'standard' | 'large'

export interface SizeResult {
  size: number
  range: [number, number]
  explanation: string
}

/**
 * Formule Mondopoint simplifiée : EU ≈ (longueur du pied en cm + 1,5) × 1,5.
 * Le +1,5 cm couvre le jeu de confort, le facteur 1,5 convertit en pointures EU.
 * Bornes : pied de 15 à 35 cm (pointures enfants à adultes).
 */
export function recommendSockSize(footLengthCm: number, shape: FootShape = 'standard'): SizeResult {
  assertRange(footLengthCm, 15, 35, 'La longueur de pied')
  const raw = (footLengthCm + 1.5) * 1.5
  const size = Math.round(raw)
  const adjustment = shape === 'large' ? 1 : shape === 'etroit' ? -1 : 0
  const finalSize = size + adjustment
  const explanation =
    shape === 'large'
      ? 'Pied large : une pointure de plus évite la compression sur les côtés.'
      : shape === 'etroit'
        ? 'Pied étroit : une pointure de moins limite les plis dans la chaussette.'
        : 'Pied standard : la pointure calculée laisse juste ce qu’il faut de jeu.'
  return { size: finalSize, range: [finalSize - 1, finalSize + 1], explanation }
}

/** Pointure EU → longueur de pied indicative (cm), pour préremplir le formulaire. */
export function shoeSizeToFootLength(size: number): number {
  assertRange(size, 20, 52, 'La pointure')
  return Math.round((size / 1.5 - 1.5) * 10) / 10
}
