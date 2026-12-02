import type { Product } from '../types'

export type TerrainAxis = 'route' | 'gravel' | 'boue' | 'montagne' | 'ville' | 'confort'

export interface TerrainPoint {
  axis: TerrainAxis
  value: number
}

const BASE: Record<string, Record<TerrainAxis, number>> = {
  route: { route: 95, gravel: 45, boue: 20, montagne: 15, ville: 70, confort: 55 },
  gravel: { route: 70, gravel: 95, boue: 65, montagne: 55, ville: 55, confort: 60 },
  montagne: { route: 25, gravel: 55, boue: 45, montagne: 95, ville: 20, confort: 60 },
  terrain: { route: 30, gravel: 60, boue: 60, montagne: 45, ville: 65, confort: 70 },
  urbain: { route: 55, gravel: 45, boue: 25, montagne: 15, ville: 95, confort: 70 },
  eau: { route: 0, gravel: 0, boue: 0, montagne: 0, ville: 0, confort: 55 },
  interieur: { route: 30, gravel: 10, boue: 0, montagne: 0, ville: 60, confort: 85 },
}

/**
 * Score par usage (0–100) : base d'environnement + bonus de tags + confort
 * issu des données produit. Fonction pure : aucun rendu, aucun id codé en dur.
 */
export function terrainScores(product: Product): TerrainPoint[] {
  const base = BASE[product.usage.environment] ?? BASE.terrain!
  const comfort = typeof product.data.comfort === 'number' ? product.data.comfort : 50
  const tags = product.tags.join(' ')
  const bonus = (needle: string, points: number, axis: TerrainAxis) =>
    tags.includes(needle) ? { axis, points } : null

  const boosts = [
    bonus('tout-terrain', 12, 'gravel'),
    bonus('aventure', 10, 'montagne'),
    bonus('endurance', 8, 'route'),
    bonus('enfant', 10, 'ville'),
    bonus('jardin', 10, 'ville'),
    bonus('étanche', 8, 'montagne'),
    bonus('transportable', 10, 'ville'),
  ].filter((item): item is { axis: TerrainAxis; points: number } => item !== null)

  const axes: TerrainAxis[] = ['route', 'gravel', 'boue', 'montagne', 'ville', 'confort']
  return axes.map((axis) => {
    const extra = boosts.filter((item) => item.axis === axis).reduce((sum, item) => sum + item.points, 0)
    const raw = axis === 'confort' ? Math.round((base[axis] + comfort) / 2) : base[axis] + extra
    return { axis, value: Math.max(0, Math.min(100, raw)) }
  })
}
