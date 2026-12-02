import { useEffect, useState } from 'react'
import type { CSSProperties } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Inspector } from '../components/Inspector'
import { MorphHeadline } from '../components/MorphHeadline'
import { ProductArt } from '../components/ProductArt'
import { fr } from '../i18n/fr'
import { activeModules } from '../modules'
import { computePersona } from '../persona/computePersona'
import { getProduct } from '../services/productService'
import { useUi } from '../state/ui'
import { buildTokens, tokensToCss } from '../theme/tokens'
import type { Product } from '../types'
import { buildVoice, summaryFor } from '../voice/buildVoice'

export function ProductPage() {
  const { id } = useParams()
  const { level, inspectorOpen } = useUi()
  const [product, setProduct] = useState<Product | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let alive = true
    setLoading(true)
    setError(null)
    getProduct(id ?? '')
      .then((item) => {
        if (!alive) return
        if (!item) setError(fr.product.notFound)
        else setProduct(item)
      })
      .catch((reason: unknown) => {
        if (alive) setError(reason instanceof Error ? reason.message : String(reason))
      })
      .finally(() => {
        if (alive) setLoading(false)
      })
    return () => {
      alive = false
    }
  }, [id])

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'auto' })
  }, [id])

  if (loading) {
    return (
      <div className="page">
        <p className="state" role="status">
          {fr.product.loading}
        </p>
      </div>
    )
  }

  if (error || !product) {
    return (
      <div className="page">
        <p className="state state--error" role="alert">
          {error ?? fr.product.notFound}
        </p>
        <Link className="btn" to="/">
          {fr.product.back}
        </Link>
      </div>
    )
  }

  const persona = computePersona(product, level)
  const tokens = buildTokens(persona)
  const voice = buildVoice(product, persona)
  const modules = activeModules({ product, persona, level })
  const style = tokensToCss(tokens) as CSSProperties

  return (
    <div className={`page product product--${persona.layout}`} style={style} data-layout={persona.layout} data-level={level}>
      <Link className="back" to="/">
        ← {fr.product.back}
      </Link>

      <div className={`product__grid ${inspectorOpen ? 'with-inspector' : ''}`}>
        <article className="sheet">
          <header className="sheet__hero">
            <div className="sheet__art">
              <ProductArt kind={product.illustration.kind} accent={tokens.accent} label={product.name} />
            </div>
            <div className="sheet__intro">
              <p className="kicker">
                {product.brand} · {product.sport}
              </p>
              <MorphHeadline text={voice.headline} />
              <p className="tagline">{voice.tagline}</p>
              <p className="summary">{summaryFor(product, persona)}</p>
              <div className="sheet__meta">
                <span>
                  {voice.labels.price} <strong>{product.price.toFixed(2).replace('.', ',')} €</strong>
                </span>
                <span>
                  {voice.labels.audience} <strong>{fr.audiences[persona.audience]}</strong>
                </span>
                <span>
                  {voice.labels.usage} <strong>{fr.environments[persona.environment]}</strong>
                </span>
              </div>
              <p className="depth-note">{voice.depthNote}</p>
              <p className="demo-note">{fr.product.demo}</p>
            </div>
          </header>

          <section className="sheet__specs" aria-labelledby="specs-title">
            <h2 id="specs-title">{voice.labels.specs}</h2>
            <dl className="specs">
              {product.specs.map((spec) => (
                <div key={spec.label}>
                  <dt>{spec.label}</dt>
                  <dd>
                    {spec.value}
                    {spec.unit ? ` ${spec.unit}` : ''}
                  </dd>
                </div>
              ))}
            </dl>
          </section>

          <section className="sheet__modules" aria-labelledby="modules-title">
            <h2 id="modules-title">{voice.labels.modules}</h2>
            <p className="muted">{fr.product.levelHint}</p>
            <div className="modules">
              {modules.map((module) => (
                <module.Component key={module.id} product={product} persona={persona} level={level} />
              ))}
            </div>
          </section>
        </article>

        {inspectorOpen ? <Inspector product={product} persona={persona} tokens={tokens} modules={modules} /> : null}
      </div>
    </div>
  )
}
