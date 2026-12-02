import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ProductCard } from '../components/ProductCard'
import { fr } from '../i18n/fr'
import { listProducts } from '../services/productService'
import { nationalTheme } from '../theme/national.config'
import type { Product } from '../types'

export function Home() {
  const [products, setProducts] = useState<Product[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let alive = true
    listProducts()
      .then((items) => {
        if (alive) setProducts(items)
      })
      .catch((reason: unknown) => {
        if (alive) setError(reason instanceof Error ? reason.message : String(reason))
      })
    return () => {
      alive = false
    }
  }, [])

  return (
    <div className="page home">
      <section className="hero" aria-labelledby="home-title">
        <p className="kicker">{fr.home.kicker}</p>
        <h1 id="home-title">{fr.home.title}</h1>
        <p className="hero__intro">{fr.home.intro}</p>
        <Link className="theme-link" to="/produit/velo-gravel-van-rysel#theme">
          {fr.home.themeLink} · {nationalTheme.title}
        </Link>
      </section>

      <section aria-labelledby="wall-title">
        <h2 id="wall-title" className="sr-only">
          {fr.home.wallLabel}
        </h2>
        {error ? (
          <p className="state state--error" role="alert">
            {error}
          </p>
        ) : products === null ? (
          <p className="state" role="status">
            {fr.product.loading}
          </p>
        ) : (
          <div className="wall">
            {products.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
