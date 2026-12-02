import { assertRange } from './validate'

export interface GearRow {
  cog: number
  developmentM: number
  speedKmh: number
}

/**
 * Développement (m) = (plateau / pignon) × circonférence de roue.
 * Vitesse (km/h) = cadence (tr/min) / 60 × développement × 3,6.
 * Bornes : plateau 20–60 dents, cadence 40–140 tr/min, roue 1–3 m.
 */
export function computeGearing(
  chainring: number,
  cassette: number[],
  cadence: number,
  wheelCircumferenceM: number,
): GearRow[] {
  assertRange(chainring, 20, 60, 'Le plateau')
  assertRange(cadence, 40, 140, 'La cadence')
  assertRange(wheelCircumferenceM, 1, 3, 'La circonférence de roue')
  if (cassette.length === 0) throw new Error('La cassette doit contenir au moins un pignon.')

  return cassette.map((cog) => {
    assertRange(cog, 9, 50, 'Le pignon')
    const development = (chainring / cog) * wheelCircumferenceM
    const speed = (cadence / 60) * development * 3.6
    return {
      cog,
      developmentM: Math.round(development * 100) / 100,
      speedKmh: Math.round(speed * 10) / 10,
    }
  })
}
