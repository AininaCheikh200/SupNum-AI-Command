# PROGRESS — Caméléon (NightShift)

Journal d'itérations. Chaque entrée indique l'objectif, ce qui a été fait, les preuves exécutées et
l'état. Aucun résultat n'est déclaré sans commande exécutée.

Branche : `Ainina200` · Worktree : `C:\Users\aaini\cameleon` · `main` jamais touchée.

---

## I1 — Socle technique

**Objectif :** projet qui démarre, typecheck strict, lint, tests et e2e outillés.

- Vite + React 19 + TypeScript strict + React Router 7, CSS natif à variables.
- `tsconfig` en mode projet (`app` / `node`), ESLint 9 + typescript-eslint + react-hooks.
- Vitest (config dédiée, `tests/unit` uniquement) et Playwright (chromium, serveur 5173).
- Scripts `dev`, `build`, `preview`, `test`, `test:e2e`, `lint`, `verify`.

**Preuves :** `npm run build` OK ; `npm run lint` OK.

---

## I2 — Moteur, données, interface

**Objectif :** les quatre couches et les cinq produits.

- `data/products.json` : 5 produits de démonstration (chaussettes, vélo gravel, ballon, tente, kayak).
- `productService` : validation stricte, erreurs listées, `ProductDataError`.
- `computePersona` : technicalité, audience, énergie, profondeur, layout, mode.
- `buildTokens` + `contrast` : palette HSL, accent accessible, typographie, densité, mouvement.
- `buildVoice` + `i18n/fr` : voix par énergie × profondeur.
- 13 modules + registre `applies`/priorité ; 12 formules pures dans `src/lib`.
- Pages Accueil / Fiche produit / À propos, Cadran Caméléon, inspecteur de persona, View Transition.

**Preuves :** `npm run build` OK ; navigation manuelle sur les 5 fiches et les 3 niveaux.

---

## I3 — Tests unitaires

**Objectif :** verrouiller chaque formule et chaque décision de persona.

- 47 tests / 5 fichiers : persona (6), contraste (2), voix (3), formules (29), modules (5).
- Cas limites testés : bornes, NaN, entrejambe > taille, cassette vide, charge > max, vent fort.
- Contraste vérifié pour 15 personas (5 produits × 3 niveaux), seuil 4,5:1.

**Preuves :** `npm test` → 47 passed.

---

## I4 — E2E, accessibilité, captures

**Objectif :** prouver les critères d'acceptation dans un vrai navigateur.

- 6 scénarios Playwright : accueil + clavier, métamorphose produit/niveau, calculateurs, axe sur
  7 pages, captures 360/768/1440 avec test de débordement, `prefers-reduced-motion`.
- Détection des erreurs et avertissements console sur les parcours principaux.

**Corrections issues des tests :**

- `label-content-name-mismatch` sur le lien de marque → `aria-label` redondant supprimé.
- Sélecteurs de résultat ambigus (le module thème est premier) → scoping par région accessible.
- Captures prises pendant l'animation du titre → attente portée à 900 ms.
- Unités dupliquées dans les specs (« Cheville cm », « 40 mm … mm ») → valeurs corrigées.

**Preuves :** `npm run test:e2e` → 6 passed ; 0 violation axe serious/critical.

---

## I5 — Finitions design et justesse métier

**Objectif :** rendre la démo crédible pour un jury et supprimer les incohérences.

- Titre découpé par mots (plus de césure « simple / ment »), animation accélérée.
- Table de caractéristiques en colonnes alignées, lisible de 360 à 1440 px.
- Modules en colonnes fluides : plus de grands trous sous les panneaux courts.
- Tente : deux specs ajoutées (arceaux, sardines) → passe en `Atelier` au niveau Sportif, ce qui
  donne les trois layouts dès l'accueil.
- Kayak : la planification « météo/imperméabilité » n'avait pas de sens → nouveau calculateur
  `planPaddle` (vent, durée, charge) + tests ; le module `conditions` est limité à montagne/eau.
- Libellés d'environnement clarifiés (« Plan d'eau », « Plein air »).
- Mur d'accueil : cinq colonnes sur grand écran, les cinq produits tiennent sur une ligne.
- README, DECISIONS et ce journal.

**Preuves :** `npm run verify` → build OK, 47 tests, lint OK, 6 e2e ; captures revues une à une.

---

## I6 — Intégration et publication

- Commit d'intégration `5ee64d3` (I1→I5), puis ce journal.
- Push sur `Ainina200`.

**Preuves :** `git log --oneline`, `git status` propre, `npm run verify` vert avant commit.

---

## État actuel

| Élément | État |
|---|---|
| Build production | ✅ `dist/` généré, ~91 kB gzip de JS applicatif |
| Tests unitaires | ✅ 47 / 47 |
| Tests e2e + axe | ✅ 6 / 6, 0 violation serious/critical |
| Lint | ✅ 0 erreur, 0 avertissement |
| Responsive 360–1440 | ✅ testé, aucun débordement horizontal |
| Console | ✅ 0 erreur / avertissement sur les parcours testés |
| Thème national | ⚠️ placeholder explicite à remplacer |
| Données produit | ⚠️ démonstration reconstituée, signalée dans l'UI |

## Reste à faire (hors périmètre démo)

- Renseigner le thème national réel dans `src/theme/national.config.ts`.
- Remplacer `data/products.json` par les données officielles si elles sont communiquées.
- Ajouter des captures au dépôt si le jury exige des preuves versionnées (dossier `reports/`
  volontairement ignoré).
