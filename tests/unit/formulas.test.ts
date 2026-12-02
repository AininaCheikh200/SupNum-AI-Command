import { describe, expect, it } from 'vitest'
import { careSteps } from '../../src/lib/care'
import { comfortLabel, comfortOf } from '../../src/lib/comfort'
import { planConditions } from '../../src/lib/conditions'
import { planPaddle } from '../../src/lib/paddle'
import { recommendFrameSize } from '../../src/lib/frameSize'
import { computeGearing } from '../../src/lib/gearing'
import { recommendSockSize, shoeSizeToFootLength } from '../../src/lib/sizeFinder'
import { compareToBaseline } from '../../src/lib/specCompare'
import { terrainScores } from '../../src/lib/terrain'
import { computeTyrePressure } from '../../src/lib/tyrePressure'
import { computeWeekBundle } from '../../src/lib/weekBundle'
import { parseProduct } from '../../src/services/productService'
import { listProducts } from '../../src/services/productService'

const products = await listProducts()
const byId = (id: string) => products.find((item) => item.id === id)!

describe('SizeFinder', () => {
  it('convertit 25 cm en pointure 40', () => {
    expect(recommendSockSize(25, 'standard').size).toBe(40)
  })
  it('ajuste selon la forme du pied', () => {
    expect(recommendSockSize(25, 'large').size).toBe(41)
    expect(recommendSockSize(25, 'etroit').size).toBe(39)
  })
  it('convertit une pointure en longueur de pied', () => {
    expect(shoeSizeToFootLength(40)).toBe(25.2)
  })
  it('rejette une longueur hors bornes', () => {
    expect(() => recommendSockSize(10)).toThrow('entre 15 et 35')
    expect(() => recommendSockSize(Number.NaN)).toThrow('nombre')
  })
})

describe('FrameSizeFinder', () => {
  it('applique la formule entrejambe × 0,65', () => {
    const result = recommendFrameSize(178, 84)
    expect(result.frameCm).toBe(55)
    expect(result.range).toEqual([53.5, 56.5])
    expect(result.formula).toContain('84 cm × 0,65')
  })
  it('rejette un entrejambe supérieur à la taille', () => {
    expect(() => recommendFrameSize(170, 170)).toThrow()
  })
  it('rejette des bornes invalides', () => {
    expect(() => recommendFrameSize(120, 80)).toThrow('entre 140 et 210')
    expect(() => recommendFrameSize(180, 50)).toThrow('entre 60 et 110')
  })
})

describe('TyrePressureCalculator', () => {
  it('donne une pression arrière supérieure à l’avant et convertit en psi', () => {
    const result = computeTyrePressure(75, 10, 40, 'gravel')
    expect(result.rearBar).toBeGreaterThan(result.frontBar)
    expect(result.frontPsi).toBe(Math.round(result.frontBar * 14.5038))
    expect(result.frontBar).toBeGreaterThanOrEqual(1.4)
  })
  it('réduit la pression dans la boue', () => {
    const gravel = computeTyrePressure(75, 10, 40, 'gravel')
    const mud = computeTyrePressure(75, 10, 40, 'mud')
    expect(mud.frontBar).toBeLessThan(gravel.frontBar)
  })
  it('avertit hors usage', () => {
    expect(computeTyrePressure(140, 25, 25, 'mud').warning).toBeDefined()
  })
  it('rejette les entrées invalides', () => {
    expect(() => computeTyrePressure(20, 10, 40, 'gravel')).toThrow('entre 30 et 150')
    expect(() => computeTyrePressure(75, 10, 70, 'gravel')).toThrow('entre 23 et 60')
  })
})

describe('GearingCalculator', () => {
  it('calcule développement et vitesse', () => {
    const rows = computeGearing(40, [11], 80, 2.15)
    expect(rows[0]!.developmentM).toBe(7.82)
    expect(rows[0]!.speedKmh).toBe(37.5)
  })
  it('rejette une cassette vide', () => {
    expect(() => computeGearing(40, [], 80, 2.15)).toThrow('au moins un pignon')
  })
  it('rejette une cadence hors bornes', () => {
    expect(() => computeGearing(40, [11], 10, 2.15)).toThrow('entre 40 et 140')
  })
})

describe('TerrainRadar', () => {
  it('donne six axes bornés', () => {
    for (const product of products) {
      const points = terrainScores(product)
      expect(points).toHaveLength(6)
      for (const point of points) {
        expect(point.value).toBeGreaterThanOrEqual(0)
        expect(point.value).toBeLessThanOrEqual(100)
      }
    }
  })
  it('place le gravel en tête pour le vélo gravel', () => {
    const points = terrainScores(byId('velo-gravel-van-rysel'))
    const gravel = points.find((point) => point.axis === 'gravel')!
    const road = points.find((point) => point.axis === 'route')!
    expect(gravel.value).toBeGreaterThan(road.value)
  })
})

describe('WeekBundle', () => {
  it('prévoit deux paires minimum', () => {
    expect(computeWeekBundle(1).pairs).toBe(2)
    expect(computeWeekBundle(3).pairs).toBe(2)
    expect(computeWeekBundle(7).pairs).toBe(4)
  })
  it('rejette une semaine invalide', () => {
    expect(() => computeWeekBundle(0)).toThrow('entre 1 et 14')
  })
})

describe('ConditionsPlanner', () => {
  it('valide une tente 2 000 mm pour 4 h de pluie', () => {
    expect(planConditions('pluie', 4, 2000, 2, 2).verdict).toBe('adapté')
  })
  it('refuse une tente trop faible pour 8 h de pluie', () => {
    expect(planConditions('pluie', 8, 2000, 2, 2).verdict).toBe('déconseillé')
  })
  it('refuse un groupe plus grand que la capacité', () => {
    expect(planConditions('sec', 4, 2000, 2, 3).verdict).toBe('déconseillé')
  })
  it('rejette une durée invalide', () => {
    expect(() => planConditions('sec', 0, 2000, 2, 1)).toThrow('entre 1 et 72')
  })
})

describe('PaddlePlanner', () => {
  it('valide une sortie calme sous la charge maximale', () => {
    expect(planPaddle('calme', 2, 85, 120).verdict).toBe('adapté')
  })
  it('refuse une charge supérieure au maximum', () => {
    expect(planPaddle('calme', 2, 130, 120).verdict).toBe('déconseillé')
  })
  it('refuse un vent fort', () => {
    expect(planPaddle('fort', 2, 85, 120).verdict).toBe('déconseillé')
  })
  it('limite puis refuse une sortie par vent modéré', () => {
    expect(planPaddle('modere', 3, 85, 120).verdict).toBe('limite')
    expect(planPaddle('modere', 6, 85, 120).verdict).toBe('déconseillé')
  })
  it('rejette une durée hors bornes', () => {
    expect(() => planPaddle('calme', 0, 85, 120)).toThrow('entre 1 et 8')
  })
})

describe('SpecCompare', () => {  it('calcule l’écart au vélo de référence', () => {
    const row = compareToBaseline(byId('velo-gravel-van-rysel')).find((item) => item.label === 'Poids')!
    expect(row.deltaPct).toBe(-10)
  })
})

describe('Comfort et entretien', () => {
  it('borne le confort et le nomme', () => {
    expect(comfortOf(byId('ballon-kipsta-first-kick'))).toBe(70)
    expect(comfortLabel(70)).toBe('Confortable')
    expect(comfortLabel(10)).toBe('Confort minimal')
  })
  it('adapte l’entretien à la laine', () => {
    expect(careSteps('100 % laine mérinos')[0]!.title).toContain('laine')
    expect(careSteps('coton')[0]!.title).toContain('30 °C')
  })
})

describe('validation des données', () => {
  it('accepte un produit minimal valide', () => {
    const product = parseProduct({
      id: 'x',
      name: 'X',
      brand: 'Y',
      category: 'test',
      sport: 'test',
      price: 1,
      audienceHint: 'beginner',
      shortDescription: 'court',
      longDescription: 'long',
      tags: ['test'],
      usage: { environment: 'urbain', intensity: 'calme', context: '' },
      illustration: { kind: 'ball', hue: 10 },
      specs: [],
      data: {},
    })
    expect(product.id).toBe('x')
  })

  it('rejette un produit incomplet avec un message lisible', () => {
    expect(() => parseProduct({ id: 'broken' })).toThrow('Données produit invalides')
  })
})
