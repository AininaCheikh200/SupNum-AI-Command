/**
 * Thème national de la Nuit de l'Info.
 *
 * Le brief n'a pas fourni la valeur de {{NATIONAL_THEME}} : ce fichier contient
 * donc un thème PLACEHOLDER clairement nommé. Tout ce qui touche au thème
 * (titre, explication, motif, copie, module) est branché ici : il suffit de
 * remplacer `placeholder` et les textes pour changer de thème en quelques minutes.
 */
export const nationalTheme = {
  id: 'placeholder',
  placeholder: true,
  title: 'Le mouvement',
  short: 'Bouger, ensemble, un peu chaque jour.',
  explanation:
    "Thème national non communiqué au moment du build : « Le mouvement » sert de placeholder. Le motif (une onde qui relie les cartes) et le module « Élan du jour » sont pilotés par ce fichier.",
  motif: 'onde',
  accentShift: 0,
  moduleEnabled: true,
  slotCopy: {
    title: "L'élan du jour",
    body: "Un petit geste sportif aujourd'hui, et la page s'en souvient. Choisissez votre élan : la description s'ajuste à votre intention.",
    choices: ['Je découvre', 'Je progresse', 'Je repousse mes limites'],
  },
} as const

export type NationalTheme = typeof nationalTheme
