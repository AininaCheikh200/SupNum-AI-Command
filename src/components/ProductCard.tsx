import { Link } from 'react-router-dom'
import type { CSSProperties } from 'react'
import { computePersona } from '../persona/computePersona'
import { buildTokens, tokensToCss } from '../theme/tokens'
import type { Product } from '../types'
import { ProductArt } from './ProductArt'

export function ProductCard({ product }: { product: Product }) {
  const persona = computePersona(product)
  const tokens = buildTokens(persona)
  return (
    <Link
      to={`/produit/${product.id}`}
      className={`card card--${persona.layout}`}
      style={tokensToCss(tokens) as CSSProperties}
    >
      <span className="card__badge">{persona.layout}</span>
      <ProductArt kind={product.illustration.kind} accent={tokens.accent} label={product.name} />
      <span className="card__brand">{product.brand}</span>
      <span className="card__name">{product.name}</span>
      <span className="card__tagline">{product.shortDescription}</span>
      <span className="card__price">{product.price.toFixed(2).replace('.', ',')} €</span>
    </Link>
  )
}
