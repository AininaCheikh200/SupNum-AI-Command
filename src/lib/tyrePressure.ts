import { assertRange } from './validate'

export type Surface = 'tarmac' | 'gravel' | 'mud'

export interface PressureResult {
  frontBar: number
  rearBar: number
  frontPsi: number
  rearPsi: number
  warning?: string
}

const SURFACE_FACTOR: Record<Surface, number> = { tarmac: 1, gravel: 0.85, mud: 0.7 }
const PSI_PER_BAR = 14.5038

/**
 * Pression de base (bar) = 1,4 + (poids total / 100) × 0,6 + (40 − largeur) × 0,012.
 * Le pneu large travaille à pression plus basse ; le terrain meuble réduit encore
 * la pression pour augmenter la surface de contact. L'avant porte 95 % de la
 * pression arrière, l'arrière 105 % de la base.
 * Bornes : cycliste 30–150 kg, vélo 5–30 kg, pneu 23–60 mm.
 */
export function computeTyrePressure(
  riderKg: number,
  bikeKg: number,
  tyreWidthMm: number,
  surface: Surface,
): PressureResult {
  assertRange(riderKg, 30, 150, 'Le poids du cycliste')
  assertRange(bikeKg, 5, 30, 'Le poids du vélo')
  assertRange(tyreWidthMm, 23, 60, 'La largeur de pneu')

  const total = riderKg + bikeKg
  const base = 1.4 + (total / 100) * 0.6 + (40 - tyreWidthMm) * 0.012
  const adjusted = base * SURFACE_FACTOR[surface]
  const front = Math.max(1, Math.min(4.2, adjusted * 0.95))
  const rear = Math.max(1.2, Math.min(4.5, adjusted * 1.05))

  let warning: string | undefined
  if (total > 115) warning = 'Poids total élevé : vérifiez la pression maximale gravée sur la jante.'
  if (tyreWidthMm < 28 && surface !== 'tarmac') warning = 'Pneu étroit pour ce terrain : risque de crevaison et de perte d’adhérence.'
  if (adjusted > 4.2) warning = 'Pression calculée très haute : réduisez si le terrain est humide.'

  return {
    frontBar: Math.round(front * 10) / 10,
    rearBar: Math.round(rear * 10) / 10,
    frontPsi: Math.round(front * PSI_PER_BAR),
    rearPsi: Math.round(rear * PSI_PER_BAR),
    warning,
  }
}
