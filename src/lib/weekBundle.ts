import { assertRange } from './validate'

export interface WeekBundleResult {
  pairs: number
  washes: number
  summary: string
}

/**
 * Une paire tient deux séances avant lavage : paires = plafond(séances / 2),
 * avec un minimum de 2 paires pour laisser sécher entre deux usages.
 * Bornes : 1 à 14 séances par semaine.
 */
export function computeWeekBundle(sessionsPerWeek: number): WeekBundleResult {
  assertRange(sessionsPerWeek, 1, 14, 'Le nombre de séances')
  const pairs = Math.max(2, Math.ceil(sessionsPerWeek / 2))
  const washes = Math.ceil(sessionsPerWeek / 2)
  return {
    pairs,
    washes,
    summary: `${pairs} paires pour couvrir ${sessionsPerWeek} séance${sessionsPerWeek > 1 ? 's' : ''}, avec environ ${washes} lavage${washes > 1 ? 's' : ''} par semaine.`,
  }
}
