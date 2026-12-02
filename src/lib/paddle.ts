import { assertRange } from './validate'
import type { ConditionsResult } from './conditions'

export type Wind = 'calme' | 'modere' | 'fort'

/**
 * Verdict pour une sortie en eau calme. Le vent et la durée décident du
 * niveau de risque, la charge embarquée est comparée à la charge maximale.
 * Règles : vent calme → sortie longue possible ; vent modéré → 4 h maximum ;
 * vent fort → on reste à quai. Dépasser la charge max est éliminatoire.
 */
export function planPaddle(wind: Wind, hours: number, loadKg: number, maxLoadKg: number): ConditionsResult {
  assertRange(hours, 1, 8, 'La durée')
  assertRange(loadKg, 0, 200, 'La charge embarquée')
  assertRange(maxLoadKg, 40, 250, 'La charge maximale')

  const checklist = ['Gilet et pagaie de rechange à bord', 'Météo et vent vérifiés 2 h avant le départ']
  if (hours >= 3) checklist.push('Emporter 1,5 L d’eau par personne')
  if (wind !== 'calme') checklist.push('Rester près de la rive et signaler son itinéraire')

  if (loadKg > maxLoadKg) {
    return {
      verdict: 'déconseillé',
      checklist,
      explanation: `Charge embarquée ${loadKg} kg > charge maximale ${maxLoadKg} kg : le kayak devient instable.`,
    }
  }

  if (wind === 'fort') {
    return { verdict: 'déconseillé', checklist, explanation: 'Vent fort : clapot et dérive, la sortie n’est pas raisonnable.' }
  }

  if (wind === 'modere' && hours > 4) {
    return {
      verdict: 'déconseillé',
      checklist,
      explanation: `Vent modéré pendant ${hours} h : le retour face au vent devient épuisant.`,
    }
  }

  if (wind === 'modere' || hours > 6) {
    return {
      verdict: 'limite',
      checklist,
      explanation:
        wind === 'modere'
          ? 'Vent modéré : sortie courte possible en restant à proximité de la rive.'
          : 'Sortie longue : prévoir une pause et surveiller l’évolution du vent.',
    }
  }

  return {
    verdict: 'adapté',
    checklist,
    explanation: `Vent calme, ${hours} h et ${loadKg} kg embarqués pour ${maxLoadKg} kg autorisés.`,
  }
}
