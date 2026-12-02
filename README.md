# Caméléon — la page produit qui se métamorphose

**Nuit de l'Info 2026 · Défi Decathlon Digital · Équipe NightShift (SupNum, Nouakchott)**

Caméléon est un **moteur de page produit** : à partir d'un simple objet JSON, il déduit une
personnalité (technicité, audience, environnement, énergie, teinte), puis génère une interface,
une voix et une sélection d'outils. Cinq produits, trois mises en page, treize modules, un seul
moteur — aucune page codée en dur par produit.

> ⚠️ **Données de démonstration.** Les cinq produits de `data/products.json` sont des données
> reconstituées pour la démo : les prix, caractéristiques et visuels ne sont **pas** officiels
> Decathlon et ne doivent pas servir d'information d'achat. Le bandeau est répété dans le pied de
> page de l'application.

> ⚠️ **Thème national = placeholder.** Le thème national n'était pas communiqué au moment du
> build. `src/theme/national.config.ts` contient un thème nommé `placeholder` (« Le mouvement »)
> qu'il suffit de remplacer. Voir [Configurer le thème national](#configurer-le-thème-national).

---

## Démarrage

Prérequis : Node.js ≥ 20 (testé avec Node 24.18 et npm 11.16).

```bash
npm ci          # installe les dépendances verrouillées
npm run dev     # http://127.0.0.1:5173
```

| Script | Effet |
|---|---|
| `npm run dev` | serveur Vite local |
| `npm run build` | typecheck strict (`tsc -b`) + build de production dans `dist/` |
| `npm run preview` | sert le build sur `http://127.0.0.1:4173` |
| `npm test` | tests unitaires Vitest (47 tests) |
| `npm run test:e2e` | tests Playwright + axe (6 scénarios) |
| `npm run lint` | ESLint (0 erreur, 0 avertissement) |
| `npm run verify` | build + tests + lint + e2e, dans cet ordre |

Le build est 100 % statique : `dist/` peut être servi par n'importe quel hébergeur de fichiers.

---

## Ce que voit le jury

1. **Le mur caméléon** (`/`) : cinq cartes, chacune déjà colorée et composée par sa persona.
2. **Une fiche produit** (`/produit/:id`) : titre animé, résumé adapté au niveau, caractéristiques,
   puis les modules choisis par le registre.
3. **Le Cadran Caméléon** (barre supérieure) : `Débutant · Sportif · Expert`. Le même produit change
   de mise en page, de ton, de profondeur et d'outils.
4. **L'inspecteur de persona** : bouton « Pourquoi cette page ressemble à ça ? » → panneau qui
   affiche technicalité, audience, environnement, énergie, mise en page, profondeur, teinte, jetons
   CSS et modules actifs.

### Les quatre métamorphoses

| # | Déclencheur | Ce qui change |
|---|---|---|
| 1 | **Changement de produit** (sélecteur ou carte) | teinte, palette, voix, modules, mise en page — transition `View Transition` (fondu + morph de l'illustration et du titre) |
| 2 | **Changement de niveau** (cadran) | technicalité forcée, profondeur de lecture 1→3, vocabulaire, modules débutant/expert, mode clair/sombre |
| 3 | **Changement de mise en page** | `Cocon` (chaleureux, centré, arrondi) · `Atelier` (éditorial, deux colonnes) · `Cockpit` (dense, monospace, sombre) |
| 4 | **Thème national** | motif d'onde dans l'en-tête et les cartes + module « L'élan du jour », pilotés par `national.config.ts` |

La transition morph utilise `document.startViewTransition` quand il est disponible ; sinon la mise à
jour est instantanée. `prefers-reduced-motion` annule toutes les durées.

---

## Architecture en quatre couches

```text
data/products.json
      │  validation stricte (productService)
      ▼
computePersona ──► buildTokens ──► variables CSS ──► rendu
      │                 │
      ├──► buildVoice ──┘
      └──► activeModules ──► modules React
```

| Couche | Fichier | Rôle |
|---|---|---|
| Données | `data/products.json`, `src/services/productService.ts` | chargement + validation typée ; une entrée invalide est signalée, pas silencieusement ignorée |
| Persona | `src/persona/computePersona.ts` | technicalité (specs, valeurs numériques, prix, tags), audience, énergie, profondeur, mise en page, mode |
| Thème | `src/theme/tokens.ts`, `contrast.ts` | teinte → palette HSL, typographie, densité, rayon, ombre, mouvement ; l'accent est assombri/éclairci jusqu'à 4,5:1 |
| Voix | `src/voice/buildVoice.ts`, `src/i18n/fr.ts` | dictionnaire français par énergie × profondeur ; aucun texte dépendant d'un id produit |
| Modules | `src/modules/index.tsx` | registre déclaratif : `applies(context)` + priorité + composant |

**Aucune couleur, aucun texte, aucun module n'est associé à un identifiant de produit.** Ajouter un
produit ne demande aucune modification de page.

### Les treize modules

| id | Titre affiché | Condition d'apparition |
|---|---|---|
| `theme-elan` | L'élan du jour | thème national activé |
| `comfort` | Confort ressenti | `data.comfort` présent |
| `size-finder` | Trouver sa taille | catégorie `chaussettes` |
| `week-bundle` | La semaine en paires | catégorie `chaussettes` |
| `care` | Bien l'entretenir | textile |
| `frame-size` | Choisir sa taille de cadre | catégorie `vélo` |
| `tyre-pressure` | Pression des pneus | catégorie `vélo` |
| `gearing` | Développement et vitesses | `data.cassette` présent |
| `terrain-radar` | Radar des terrains | environnement ≠ `eau` |
| `conditions` | Planifier la sortie / Préparer la navigation | montagne ou eau |
| `spec-compare` | Face à la référence | specs numériques comparables |
| `beginner-tips` | Conseils de départ / Premiers pas | audience enfant ou débutant |
| `expert-notes` | Notes d'expert | profondeur 3 |

Chaque module est un calculateur déterministe et testé (`src/lib/*.ts`) : taille de chaussette
(Mondopoint simplifié), taille de cadre (entrejambe × 0,65), pression pneus (poids, largeur,
terrain), braquets (développement et vitesse), radar de terrains, verdict météo/imperméabilité,
verdict navigation (vent/charge), comparateur de specs, entretien, confort.

---

## Ajouter un produit

1. Copier un objet de `data/products.json`.
2. Donner un `id` unique, un `category`, un `usage.environment`, des `specs` et les `data` utiles
   (`comfort`, `cassette`, `waterproofMm`, `maxLoadKg`…).
3. Recharger : la persona, le thème, la voix et les modules se recalculent.

Une entrée incomplète lève `ProductDataError` avec la liste des champs fautifs (testé).

## Configurer le thème national

Tout est dans `src/theme/national.config.ts` :

```ts
export const nationalTheme = {
  id: 'placeholder',
  placeholder: true,        // passe à false quand le vrai thème est saisi
  title: 'Le mouvement',
  explanation: '…',
  motif: 'onde',            // motif d'en-tête/cartes
  moduleEnabled: true,      // affiche « L'élan du jour »
  slotCopy: { title, body, choices },
}
```

Remplacer `title`, `explanation`, `slotCopy` et éventuellement `motif` suffit : aucune page à
modifier. Le placeholder est affiché comme tel dans le pied de page et la page « À propos ».

---

## Accessibilité et qualité

- **WCAG AA** : contrastes texte/fond, texte/surface, texte secondaire et bouton accent vérifiés par
  test unitaire pour **15 personas** (5 produits × 3 niveaux).
- **axe-core** : 0 violation `serious`/`critical` sur l'accueil, la page À propos et les 5 fiches.
- Navigation clavier complète, lien d'évitement, `aria-pressed` sur le cadran, `aria-live` sur les
  résultats de calcul, `aria-label` sur chaque graphique SVG.
- Responsive de **360 px à 1440 px** ; test de débordement horizontal automatisé aux trois largeurs.
- **0 erreur / avertissement console** vérifié par test sur les parcours principaux.
- `prefers-reduced-motion` respecté (durées annulées, pas de View Transition).
- TypeScript `strict`, ESLint sans avertissement.

### Preuves de test

```bash
npm test        # 47 tests unitaires, 5 fichiers
npm run test:e2e  # 6 scénarios Playwright + axe + captures 360/768/1440
```

Les captures sont écrites dans `reports/screenshots/` (dossier ignoré par Git, régénéré à chaque
exécution) : 5 produits × 3 largeurs = 15 images.

## Limites assumées

- **Données de démonstration reconstituées** : les fichiers fournis par l'organisation n'étaient pas
  disponibles ; tout est signalé dans l'UI et ce README.
- **Pas de backend** : catalogue statique, pas de panier ni de compte.
- **Thème national en placeholder**, à remplacer en premier.
- **Illustrations SVG maison**, pas de photos produit officielles.
- Les formules sont des modèles simplifiés et explicités dans le code ; elles ne remplacent pas les
  guides de taille officiels.

## Structure

```text
data/products.json          catalogue de démonstration
src/persona/                produit → persona
src/theme/                  persona → jetons CSS, contraste, thème national
src/voice/                  persona → voix française
src/lib/                    formules pures et testées
src/modules/                registre + panneaux interactifs
src/components/             barre, cartes, inspecteur, illustrations, pied de page
src/pages/                  accueil, fiche produit, à propos
tests/unit/                 Vitest
tests/e2e/                  Playwright + axe
```

---

## English abstract

Caméléon is a product-page engine: one JSON catalogue drives persona inference, design tokens,
French copywriting and a registry of 13 interactive modules. Five demo products, three layouts
(Cocon / Atelier / Cockpit), four metamorphoses including a View Transition morph. All product data
is **demonstration data** and the national theme is an explicit placeholder. Stack: Vite, React,
TypeScript (strict), plain CSS variables, React Router, Vitest, Playwright, axe.

---

Équipe **NightShift** — SupNum, Nouakchott — Nuit de l'Info 2026.
