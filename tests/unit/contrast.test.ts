import { describe, expect, it } from 'vitest'
import { contrastRatio } from '../../src/theme/contrast'
import { buildTokens } from '../../src/theme/tokens'
import { computePersona } from '../../src/persona/computePersona'
import { listProducts } from '../../src/services/productService'
import type { Level } from '../../src/types'

const levels: Level[] = ['debutant', 'sportif', 'expert']
const products = await listProducts()

describe('contraste WCAG AA', () => {
  it('atteint 4,5:1 pour le texte et 4,5:1 pour le bouton accent, sur chaque persona', () => {
    for (const product of products) {
      for (const level of levels) {
        const tokens = buildTokens(computePersona(product, level))
        const label = `${product.id}/${level}`
        expect(contrastRatio(tokens.text, tokens.bg), `texte/fond ${label}`).toBeGreaterThanOrEqual(4.5)
        expect(contrastRatio(tokens.text, tokens.surface), `texte/surface ${label}`).toBeGreaterThanOrEqual(4.5)
        expect(contrastRatio(tokens.muted, tokens.bg), `secondaire/fond ${label}`).toBeGreaterThanOrEqual(4.5)
        expect(contrastRatio(tokens.accentContrast, tokens.accent), `bouton ${label}`).toBeGreaterThanOrEqual(4.5)
      }
    }
  })

  it('refuse une couleur mal formée', () => {
    expect(() => contrastRatio('#fff', '#000')).toThrow()
  })
})
