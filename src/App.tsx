import { lazy, Suspense } from 'react'
import { Route, Routes } from 'react-router-dom'
import { Footer } from './components/Footer'
import { TopBar } from './components/TopBar'
import { fr } from './i18n/fr'

const Home = lazy(() => import('./pages/Home').then((module) => ({ default: module.Home })))
const ProductPage = lazy(() => import('./pages/ProductPage').then((module) => ({ default: module.ProductPage })))
const About = lazy(() => import('./pages/About').then((module) => ({ default: module.About })))

export function App() {
  return (
    <>
      <a className="skip-link" href="#contenu">
        {fr.nav.skip}
      </a>
      <TopBar />
      <main id="contenu" tabIndex={-1}>
        <Suspense
          fallback={
            <p className="state" role="status">
              {fr.product.loading}
            </p>
          }
        >
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/produit/:id" element={<ProductPage />} />
            <Route path="/a-propos" element={<About />} />
            <Route
              path="*"
              element={
                <div className="page">
                  <p className="state state--error" role="alert">
                    {fr.product.notFound}
                  </p>
                </div>
              }
            />
          </Routes>
        </Suspense>
      </main>
      <Footer />
    </>
  )
}
