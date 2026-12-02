import { useEffect, useState } from 'react'
import { NavLink, useLocation, useNavigate, useParams } from 'react-router-dom'
import { fr } from '../i18n/fr'
import { withMorph } from '../lib/morph'
import { listProducts } from '../services/productService'
import { useUi } from '../state/ui'
import type { Level, Product } from '../types'

const LEVELS: Level[] = ['debutant', 'sportif', 'expert']

export function TopBar() {
  const { level, setLevel, inspectorOpen, setInspectorOpen } = useUi()
  const [products, setProducts] = useState<Product[]>([])
  const [mobileOpen, setMobileOpen] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()
  const { id } = useParams()

  useEffect(() => {
    let alive = true
    listProducts().then((items) => {
      if (alive) setProducts(items)
    })
    return () => {
      alive = false
    }
  }, [])

  const onProduct = location.pathname.startsWith('/produit/')

  return (
    <header className="topbar">
      <div className="topbar__inner">
        <NavLink to="/" className="brand">
          <span aria-hidden="true" className="brand__dot" />
          Caméléon
          <span className="brand__by">{fr.app.by}</span>
        </NavLink>

        <button
          type="button"
          className="topbar__burger"
          aria-expanded={mobileOpen}
          aria-controls="topbar-nav"
          onClick={() => setMobileOpen((open) => !open)}
        >
          Menu
        </button>

        <nav id="topbar-nav" className={`topbar__nav ${mobileOpen ? 'is-open' : ''}`} aria-label="Navigation principale">
          <NavLink to="/" end>
            {fr.nav.home}
          </NavLink>
          <NavLink to="/a-propos">{fr.nav.about}</NavLink>
        </nav>

        {products.length > 0 ? (
          <div className="switcher">
            <label htmlFor="product-switcher" className="sr-only">
              {fr.nav.switcher}
            </label>
            <select
              id="product-switcher"
              value={onProduct ? (id ?? '') : ''}
              onChange={(event) => {
                const target = event.target.value
                if (!target) return
                withMorph(() => navigate(`/produit/${target}`))
              }}
            >
              <option value="">{fr.nav.switcher}</option>
              {products.map((product) => (
                <option key={product.id} value={product.id}>
                  {product.name}
                </option>
              ))}
            </select>
          </div>
        ) : null}

        <div className="dial" role="group" aria-label={fr.nav.level}>
          {LEVELS.map((item) => (
            <button
              key={item}
              type="button"
              aria-pressed={level === item}
              className={level === item ? 'is-active' : ''}
              onClick={() => withMorph(() => setLevel(item))}
            >
              {fr.levels[item]}
            </button>
          ))}
        </div>

        {onProduct ? (
          <button
            type="button"
            className="inspect-toggle"
            aria-expanded={inspectorOpen}
            onClick={() => setInspectorOpen(!inspectorOpen)}
          >
            {inspectorOpen ? fr.nav.inspectClose : fr.nav.inspect}
          </button>
        ) : null}
      </div>
    </header>
  )
}
