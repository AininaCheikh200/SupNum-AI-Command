# DECISIONS — Caméléon (NightShift)

Journal des décisions techniques. Format court : décision, raison, alternatives écartées, impact.

---

## D1 — Moteur piloté par les données, pas par des pages

**Date :** 2026-12-02
**Décision :** une seule page produit générique. `data/products.json` → `computePersona` →
`buildTokens` / `buildVoice` / `activeModules` → rendu.
**Raison :** le brief exige « un seul moteur, 4+ produits, aucune duplication ». Un produit doit
pouvoir être ajouté sans écrire de JSX.
**Alternatives :** une page par produit (rejetée : duplication, impossible à généraliser) ; un CMS
(rejeté : hors périmètre, ajoute un backend).
**Impact :** tout ce qui est spécifique à un produit vit dans les données ; les conditions de modules
sont déclaratives (`applies`), testées.

## D2 — Persona calculée, jamais stockée

**Date :** 2026-12-02
**Décision :** technicalité, audience, énergie, profondeur, mise en page et mode sont dérivés à
l'exécution par des formules pures.
**Raison :** garantit la cohérence produit ↔ niveau ↔ thème et rend l'inspecteur honnête : il affiche
ce qui est réellement appliqué.
**Alternatives :** champs `persona` manuels dans le JSON (rejetés : risque d'incohérence et de
« triche » par produit).
**Impact :** `computePersona` est couvert par 6 tests ; les seuils (65 / 40 de technicalité) sont
explicites dans le code.

## D3 — Thème par variables CSS, contraste calculé

**Date :** 2026-12-02
**Décision :** la persona produit un objet de jetons converti en variables CSS inline ; l'accent est
assombri (clair) ou éclairci (sombre) par pas de 2 % jusqu'à atteindre 4,5:1 avec blanc ou noir.
**Raison :** CSS variables = métamorphose sans rechargement, compatible View Transition, et garantit
AA quel que soit le produit.
**Alternatives :** classes CSS par produit (rejetées : N produits = N thèmes) ; bibliothèque de
thèmes (rejetée : dépendance inutile).
**Impact :** test unitaire de contraste sur 15 personas ; `readableOn` choisit la couleur du texte des
boutons.

## D4 — Trois mises en page dérivées de la technicalité et de l'audience

**Date :** 2026-12-02
**Décision :** `Cocon` si audience enfant ou technicalité < 40 ; `Cockpit` si technicalité ≥ 65 ;
`Atelier` sinon.
**Raison :** donne un résultat lisible et immédiatement différencié, tout en restant calculé.
**Alternatives :** mise en page choisie dans le JSON (rejetée : le produit ne « décide » plus).
**Impact :** les trois layouts sont visibles dès la démo (chaussettes/ballon → Cocon, tente/kayak →
Atelier, vélo → Cockpit) et changent avec le cadran.

## D5 — Voix française par énergie × profondeur

**Date :** 2026-12-02
**Décision :** dictionnaire `fr.voice` indexé par `energy` (calme, ludique, dynamique, sérieux) et par
`depth` (1–3) pour les libellés et la note de lecture.
**Raison :** sépare le ton (émotion) de la densité (information) ; aucun texte lié à un id.
**Alternatives :** templates par catégorie (rejetés : rigides) ; LLM à l'exécution (rejeté : latence,
coût, non-déterminisme en démo).
**Impact :** 3 tests de voix ; le résumé s'allonge avec la profondeur.

## D6 — Registre de modules déclaratif

**Date :** 2026-12-02
**Décision :** chaque module = `{ id, title, priority, applies(context), Component }`. Le rendu trie
par priorité et n'affiche que les modules applicables.
**Raison :** ajouter un outil = ajouter une entrée ; aucune condition dans la page.
**Alternatives :** `if` dans la page produit (rejetés : couplage fort) ; chargement dynamique par
produit (rejeté : complexité).
**Impact :** 13 modules ; 4 tests vérifient l'absence d'outils vélo sur des chaussettes, la bascule
débutant/expert et l'ordre de priorité.

## D7 — Formules maison, déterministes et testées

**Date :** 2026-12-02
**Décision :** chaque calculateur est une fonction pure dans `src/lib`, avec bornes explicites et
messages d'erreur en français.
**Raison :** le jury peut vérifier chaque chiffre ; les tests couvrent les bornes et les cas
dégénérés ; aucun réseau.
**Alternatives :** bibliothèque de calcul (rejetée : aucune ne couvre ce besoin) ; valeurs figées
(rejetées : ce serait de la fausse interactivité).
**Impact :** 27 tests de formules (taille, cadre, pression, braquets, terrain, météo, navigation,
comparaison, entretien, confort).

## D8 — Données de démonstration reconstituées, assumées

**Date :** 2026-12-02
**Décision :** le `products.json` de l'organisation étant absent du dépôt, cinq produits sont
reconstitués à partir du brief ; le caractère non officiel est affiché dans la fiche, le pied de page
et le README.
**Raison :** impossible d'utiliser des données non fournies ; il fallait néanmoins une démo crédible
et générique.
**Alternatives :** attendre les données (rejetée : bloque la livraison) ; données inventées sans
mention (rejetée : malhonnête).
**Impact :** le 5ᵉ produit (kayak) prouve que le moteur accepte un produit hors brief initial.

## D9 — Thème national en placeholder explicite

**Date :** 2026-12-02
**Décision :** `src/theme/national.config.ts` expose `id: 'placeholder'`, `placeholder: true` et des
textes clairement provisoires ; l'UI affiche « (placeholder) ».
**Raison :** le thème national n'était pas connu ; il faut pouvoir le changer en minutes.
**Alternatives :** thème inventé présenté comme officiel (rejetée) ; pas de module national (rejetée :
exigence du brief).
**Impact :** un seul fichier à éditer ; motif et module suivent la config.

## D10 — Accessibilité vérifiée par tests, pas par intention

**Date :** 2026-12-02
**Décision :** contraste calculé et testé, axe-core en e2e, test de débordement à 360/768/1440,
détection des erreurs console, `prefers-reduced-motion`.
**Raison :** WCAG AA et « zéro erreur console » sont des critères d'acceptation, pas des options.
**Alternatives :** audit manuel seul (rejeté : non reproductible).
**Impact :** deux bugs réels ont été trouvés et corrigés par ces tests (mismatch `aria-label` sur la
marque, unités dupliquées dans les specs).

## D11 — Worktree Git séparé et branche dédiée

**Date :** 2026-12-02
**Décision :** développement dans le worktree `C:\Users\aaini\cameleon` sur la branche `Ainina200` ;
`main` n'est jamais touchée.
**Raison :** le dépôt héberge aussi la plateforme SUPNUM sur une autre branche ; le worktree évite
tout mélange de configuration.
**Impact :** commits et push sur `Ainina200` uniquement ; le rapport final documente la procédure.

## D12 — Pas de dépendance UI

**Date :** 2026-12-02
**Décision :** CSS écrit à la main avec variables ; aucune bibliothèque de composants ni de
graphiques.
**Raison :** budget de bundle, contrôle total du thème dynamique, SVG faits main pour les jauges et
radars.
**Alternatives :** Tailwind (rejeté : le thème repose sur des variables calculées), Recharts (rejeté :
poids et style imposé).
**Impact :** ~91 kB gzip de JS applicatif ; les visuels suivent la teinte de la persona.
