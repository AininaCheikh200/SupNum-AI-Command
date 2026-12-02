import { assertRange } from './validate'

export interface FrameResult {
  frameCm: number
  range: [number, number]
  formula: string
  explanation: string
}

/**
 * Formule géométrique gravel/route : taille de cadre (cm) = entrejambe (cm) × 0,65.
 * Le facteur 0,65 est la valeur retenue pour une géométrie gravel endurance ;
 * la plage ±1,5 cm couvre les préférences de pilotage (plus court = vif,
 * plus long = stable).
 */
export function recommendFrameSize(riderHeightCm: number, inseamCm: number): FrameResult {
  assertRange(riderHeightCm, 140, 210, 'La taille du cycliste')
  assertRange(inseamCm, 60, 110, 'L’entrejambe')
  if (inseamCm >= riderHeightCm) throw new Error('L’entrejambe doit être inférieur à la taille.')
  const frameCm = Math.round(inseamCm * 0.65)
  return {
    frameCm,
    range: [frameCm - 1.5, frameCm + 1.5],
    formula: `${inseamCm} cm × 0,65 = ${frameCm} cm`,
    explanation:
      'Prenez la borne basse pour un pilotage vif, la borne haute pour plus de stabilité en descente. Vérifiez toujours la garde au sol et la longueur de potence.',
  }
}
