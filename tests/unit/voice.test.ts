import { describe, expect, it } from 'vitest'
import { buildVoice, summaryFor } from '../../src/voice/buildVoice'
import { computePersona } from '../../src/persona/computePersona'
import { listProducts } from '../../src/services/productService'

const products = await listProducts()

describe('voix', () => {
  it('adapte le ton à l’énergie, jamais à l’id', () => {
    const socks = products.find((item) => item.id === 'chaussettes-run-500')!
    const bike = products.find((item) => item.id === 'velo-gravel-van-rysel')!
    const calm = buildVoice(socks, computePersona(socks, 'debutant'))
    const serious = buildVoice(bike, computePersona(bike, 'expert'))
    expect(calm.tagline).not.toBe(serious.tagline)
    expect(calm.headline).toContain(socks.name)
    expect(serious.headline).toContain(bike.name)
  })

  it('fait grandir la profondeur de lecture', () => {
    const bike = products.find((item) => item.id === 'velo-gravel-van-rysel')!
    const short = buildVoice(bike, computePersona(bike, 'debutant'))
    const deep = buildVoice(bike, computePersona(bike, 'expert'))
    expect(short.labels.specs).toBe('Les essentiels')
    expect(deep.labels.specs).toBe('Fiche technique')
    expect(deep.depthNote).not.toBe(short.depthNote)
  })

  it('raccourcit le résumé en profondeur 1', () => {
    const product = products[0]!
    expect(summaryFor(product, computePersona(product, 'debutant'))).toBe(product.shortDescription)
    expect(summaryFor(product, computePersona(product, 'expert'))).toBe(product.longDescription)
  })
})
