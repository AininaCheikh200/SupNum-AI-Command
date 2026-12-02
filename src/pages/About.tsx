import { fr } from '../i18n/fr'
import { nationalTheme } from '../theme/national.config'

export function About() {
  return (
    <div className="page about">
      <h1>{fr.about.title}</h1>
      <p className="lead">{fr.about.intro}</p>

      <section aria-labelledby="arch-title">
        <h2 id="arch-title">{fr.about.architecture}</h2>
        <ol className="layers">
          {fr.about.layers.map(([title, body]) => (
            <li key={title}>
              <strong>{title}</strong>
              <p>{body}</p>
            </li>
          ))}
        </ol>
        <pre className="diagram" aria-label="Schéma textuel de l’architecture">
{`products.json
   │  (validation)
   ▼
productService ──► computePersona ──► buildTokens ──► CSS variables
                        │                  │
                        ├──► buildVoice ───┘
                        └──► activeModules ──► page`}
        </pre>
      </section>

      <section aria-labelledby="theme-title">
        <h2 id="theme-title">{fr.about.theme}</h2>
        <p>
          {nationalTheme.placeholder
            ? `Le thème national n’a pas été communiqué : « ${nationalTheme.title} » sert de placeholder, clairement nommé dans src/theme/national.config.ts.`
            : `Thème national : ${nationalTheme.title}.`}{' '}
          Il apparaît d’abord comme motif d’onde dans les cartes et l’en-tête, puis comme module interactif « {nationalTheme.slotCopy.title} » sur chaque fiche produit.
          Tout est piloté par un seul fichier : changer le thème ne demande aucune modification de page.
        </p>
      </section>

      <section aria-labelledby="add-title">
        <h2 id="add-title">{fr.about.addProduct}</h2>
        <p>{fr.about.addProductBody}</p>
      </section>

      <section aria-labelledby="team-title">
        <h2 id="team-title">{fr.about.team}</h2>
        <p>{fr.about.teamBody}</p>
      </section>

      <p className="disclaimer">{fr.about.disclaimer}</p>
    </div>
  )
}
