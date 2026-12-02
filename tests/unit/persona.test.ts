import { describe, expect, it } from 'vitest'
import { computePersona, technicalityOf } from '../../src/persona/computePersona'
import { listProducts } from '../../src/services/productService'

const products = await listProducts()
const byId = (id: string) => {
  const product = products.find((item) => item.id === id)
  if (!product) throw new Error(`produit manquant : ${id}`)
  return product
}

describe('computePersona', () => {
  it('charge les cinq produits de démonstration', () => {
    expect(products).toHaveLength(5)
  })

  it('calcule une technicalité plus haute pour le vélo que pour les chaussettes', () => {
    expect(technicalityOf(byId('velo-gravel-van-rysel'))).toBeGreaterThan(technicalityOf(byId('chaussettes-run-500')))
  })

  it('respecte les bornes de technicalité', () => {
    for (const product of products) {
      const value = technicalityOf(product)
      expect(value).toBeGreaterThanOrEqual(0)
      expect(value).toBeLessThanOrEqual(100)
    }
  })

  it('change de mise en page avec le niveau', () => {
    const socks = byId('chaussettes-run-500')
    expect(computePersona(socks, 'debutant').layout).toBe('cocon')
    expect(computePersona(socks, 'expert').layout).toBe('cockpit')
    expect(computePersona(byId('velo-gravel-van-rysel')).layout).toBe('cockpit')
  })

  it('force la profondeur et la technicalité du niveau expert', () => {
    const persona = computePersona(byId('ballon-kipsta-first-kick'), 'expert')
    expect(persona.depth).toBe(3)
    expect(persona.technicality).toBeGreaterThanOrEqual(70)
    expect(persona.mood).toBe('dark')
  })

  it('garde l’audience enfant pour un ballon même en niveau sportif', () => {
    expect(computePersona(byId('ballon-kipsta-first-kick'), 'sportif').audience).toBe('kid')
  })
})
