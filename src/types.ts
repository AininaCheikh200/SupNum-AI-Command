export type Environment = 'route' | 'gravel' | 'montagne' | 'urbain' | 'interieur' | 'eau' | 'terrain'
export type Audience = 'kid' | 'beginner' | 'sportif' | 'expert'
export type Level = 'debutant' | 'sportif' | 'expert'
export type LayoutId = 'cocon' | 'atelier' | 'cockpit'
export type Energy = 'calme' | 'ludique' | 'dynamique' | 'serieux'

export interface Spec {
  label: string
  value: string
  unit?: string
  numeric?: number
}

export interface Product {
  id: string
  name: string
  brand: string
  category: string
  sport: string
  price: number
  audienceHint: Audience
  shortDescription: string
  longDescription: string
  tags: string[]
  usage: { environment: Environment; intensity: 'calme' | 'moderee' | 'intense'; context: string }
  illustration: { kind: string; hue: number }
  specs: Spec[]
  data: Record<string, number | number[]>
}

export interface Persona {
  technicality: number
  audience: Audience
  environment: Environment
  energy: Energy
  hue: number
  level: Level
  depth: 1 | 2 | 3
  layout: LayoutId
  mood: 'light' | 'dark'
}

export interface DesignTokens {
  bg: string
  surface: string
  text: string
  muted: string
  accent: string
  accentContrast: string
  border: string
  radius: string
  fontHeading: string
  fontBody: string
  fontMono: string
  scale: string
  weightHeading: number
  tracking: string
  leading: string
  space: string
  shadow: string
  motion: string
  mood: 'light' | 'dark'
  layout: LayoutId
}

export interface Voice {
  headline: string
  tagline: string
  cta: string
  labels: {
    specs: string
    modules: string
    usage: string
    audience: string
    price: string
  }
  depthNote: string
}
