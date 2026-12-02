import { assertRange } from './validate'

export type Weather = 'sec' | 'pluie' | 'froid' | 'chaud'

export interface ConditionsResult {
  verdict: 'adapté' | 'limite' | 'déconseillé'
  checklist: string[]
  explanation: string
}

/**
 * Verdict déterministe : l'imperméabilité du produit (mm) est comparée à un
 * seuil qui dépend de la météo et de la durée. 1 000 mm suffit pour une averse
 * courte, 3 000 mm pour une pluie soutenue de plusieurs heures.
 */
export function planConditions(
  weather: Weather,
  hours: number,
  waterproofMm: number,
  capacity: number,
  people: number,
): ConditionsResult {
  assertRange(hours, 1, 72, 'La durée')
  assertRange(people, 1, 12, 'Le nombre de personnes')
  if (capacity < people) {
    return {
      verdict: 'déconseillé',
      checklist: ['Prévoir un abri supplémentaire', 'Réduire la durée ou le groupe'],
      explanation: `Capacité annoncée : ${capacity} personne(s) pour ${people} demandée(s).`,
    }
  }

  const threshold = weather === 'pluie' ? 1000 + Math.min(2000, hours * 250) : 800
  const checklist = ['Vérifier la météo 2 h avant le départ']
  if (weather === 'pluie') checklist.push('Ajouter une bâche et des sardines de rechange')
  if (weather === 'froid') checklist.push('Sac de couchage adapté et couche isolante')
  if (weather === 'chaud') checklist.push('Réserver une zone d’ombre et 2 L d’eau par personne')
  if (hours > 12) checklist.push('Prévoir un point de repli à mi-parcours')

  if (waterproofMm >= threshold) {
    return { verdict: 'adapté', checklist, explanation: `Imperméabilité ${waterproofMm} mm ≥ seuil ${threshold} mm pour ${hours} h.` }
  }
  if (waterproofMm >= threshold * 0.7) {
    return { verdict: 'limite', checklist, explanation: `Imperméabilité ${waterproofMm} mm proche du seuil ${threshold} mm : ça passe, sans garantie.` }
  }
  return {
    verdict: 'déconseillé',
    checklist,
    explanation: `Imperméabilité ${waterproofMm} mm trop faible face à un seuil de ${threshold} mm.`,
  }
}
