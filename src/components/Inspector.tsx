import { fr } from '../i18n/fr'
import type { ModuleDef } from '../modules'
import type { DesignTokens, Persona, Product } from '../types'

export function Inspector({
  product,
  persona,
  tokens,
  modules,
}: {
  product: Product
  persona: Persona
  tokens: DesignTokens
  modules: ModuleDef[]
}) {
  return (
    <aside className="inspector" aria-label={fr.inspector.title}>
      <h2>{fr.inspector.title}</h2>
      <p className="muted">{fr.inspector.explanation}</p>
      <dl className="inspector__grid">
        <div>
          <dt>{fr.inspector.technicality}</dt>
          <dd>
            <span className="meter" aria-hidden="true">
              <span style={{ width: `${persona.technicality}%` }} />
            </span>
            {persona.technicality}/100
          </dd>
        </div>
        <div>
          <dt>{fr.inspector.audience}</dt>
          <dd>{fr.audiences[persona.audience]}</dd>
        </div>
        <div>
          <dt>{fr.inspector.environment}</dt>
          <dd>{fr.environments[persona.environment]}</dd>
        </div>
        <div>
          <dt>{fr.inspector.energy}</dt>
          <dd>{fr.energies[persona.energy]}</dd>
        </div>
        <div>
          <dt>{fr.inspector.layout}</dt>
          <dd>{fr.layouts[persona.layout]}</dd>
        </div>
        <div>
          <dt>{fr.inspector.depth}</dt>
          <dd>{persona.depth}/3</dd>
        </div>
      </dl>

      <h3>{fr.inspector.tokens}</h3>
      <ul className="swatches">
        {(
          [
            ['--bg', tokens.bg],
            ['--surface', tokens.surface],
            ['--text', tokens.text],
            ['--accent', tokens.accent],
          ] as const
        ).map(([name, color]) => (
          <li key={name}>
            <span className="swatch" style={{ background: color }} aria-hidden="true" />
            <code>{name}</code>
            <span>{color}</span>
          </li>
        ))}
      </ul>

      <h3>{fr.inspector.modules}</h3>
      <ul className="inspector__modules">
        {modules.map((module) => (
          <li key={module.id}>
            {module.title} <code>{module.id}</code>
          </li>
        ))}
      </ul>
      <p className="muted">
        {product.brand} · {product.category} · teinte {persona.hue}°
      </p>
    </aside>
  )
}
