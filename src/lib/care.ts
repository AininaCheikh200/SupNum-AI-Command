export interface CareStep {
  icon: string
  title: string
  detail: string
}

/** Conseils d'entretien textile, choisis par matière et non par produit. */
export function careSteps(material: string): CareStep[] {
  const wool = /laine|mérinos/i.test(material)
  return [
    {
      icon: '🫧',
      title: wool ? 'Lavage main ou laine, 30 °C' : 'Machine à 30 °C',
      detail: wool ? 'Programme laine, essorage doux, sans adoucissant.' : 'À l’envers, avec des couleurs proches, sans adoucissant.',
    },
    { icon: '🚫', title: 'Pas de sèche-linge', detail: 'Séchage à l’air libre, à plat pour garder l’élasticité.' },
    { icon: '🧺', title: 'Pas de fer à repasser', detail: 'La chaleur déforme les fibres synthétiques et les élasthannes.' },
    { icon: '☀️', title: 'Séchage à l’ombre', detail: 'Évitez le plein soleil prolongé qui ternit les couleurs.' },
  ]
}
