import { describe, expect, it } from 'vitest'
import { activeModules } from '../../src/modules'
import { computePersona } from '../../src/persona/computePersona'
import { listProducts } from '../../src/services/productService'

const products = await listProducts()
const byId = (id: string) => products.find((item) => item.id === id)!

describe('registre de modules', () => {
  it('ne montre pas les outils vélo sur des chaussettes', () => {
    const product = byId('chaussettes-run-500')
    const ids = activeModules({ product, persona: computePersona(product), level: 'sportif' }).map((module) => module.id)
    expect(ids).toContain('size-finder')
    expect(ids).not.toContain('tyre-pressure')
  })

  it('ajoute les conseils débutant au niveau débutant et les notes expertes au niveau expert', () => {
    const product = byId('chaussettes-run-500')
    const beginner = activeModules({ product, persona: computePersona(product, 'debutant'), level: 'debutant' }).map((m) => m.id)
    const expert = activeModules({ product, persona: computePersona(product, 'expert'), level: 'expert' }).map((m) => m.id)
    expect(beginner).toContain('beginner-tips')
    expect(beginner).not.toContain('expert-notes')
    expect(expert).toContain('expert-notes')
    expect(expert).not.toContain('beginner-tips')
  })

  it('réserve la planification météo à la tente et la navigation au kayak', () => {
    const tent = byId('tente-quechua-mh100')
    const kayak = byId('kayak-itiwit-100')
    const ball = byId('ballon-kipsta-first-kick')
    expect(activeModules({ product: tent, persona: computePersona(tent), level: 'sportif' }).map((m) => m.id)).toContain('conditions')
    expect(activeModules({ product: kayak, persona: computePersona(kayak), level: 'sportif' }).map((m) => m.id)).toContain('conditions')
    expect(activeModules({ product: ball, persona: computePersona(ball), level: 'sportif' }).map((m) => m.id)).not.toContain('conditions')
  })

  it('trie par priorité', () => {    const product = byId('velo-gravel-van-rysel')
    const modules = activeModules({ product, persona: computePersona(product), level: 'sportif' })
    const priorities = modules.map((module) => module.priority)
    expect([...priorities].sort((a, b) => a - b)).toEqual(priorities)
  })
})
