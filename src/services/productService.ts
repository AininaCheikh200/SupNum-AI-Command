import raw from '../../data/products.json'
import type { Audience, Environment, Product, Spec } from '../types'

export class ProductDataError extends Error {
  constructor(public readonly issues: string[]) {
    super(`Données produit invalides : ${issues.join(' ; ')}`)
    this.name = 'ProductDataError'
  }
}

const AUDIENCES: Audience[] = ['kid', 'beginner', 'sportif', 'expert']
const ENVIRONMENTS: Environment[] = ['route', 'gravel', 'montagne', 'urbain', 'interieur', 'eau', 'terrain']

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function text(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0
}

function parseSpecs(value: unknown, issues: string[]): Spec[] {
  if (!Array.isArray(value)) {
    issues.push('specs doit être une liste')
    return []
  }
  return value.flatMap((item, index) => {
    if (!isRecord(item) || !text(item.label) || !text(item.value)) {
      issues.push(`specs[${index}] doit contenir label et value`)
      return []
    }
    const spec: Spec = { label: item.label, value: item.value }
    if (text(item.unit)) spec.unit = item.unit
    if (typeof item.numeric === 'number' && Number.isFinite(item.numeric)) spec.numeric = item.numeric
    return [spec]
  })
}

export function parseProduct(value: unknown, index = 0): Product {
  const issues: string[] = []
  if (!isRecord(value)) throw new ProductDataError([`produit ${index} : objet attendu`])

  for (const key of ['id', 'name', 'brand', 'category', 'sport', 'shortDescription', 'longDescription'] as const) {
    if (!text(value[key])) issues.push(`${key} manquant`)
  }
  if (typeof value.price !== 'number' || !Number.isFinite(value.price) || value.price < 0) {
    issues.push('price doit être un nombre positif')
  }
  if (!AUDIENCES.includes(value.audienceHint as Audience)) issues.push('audienceHint inconnu')
  if (!Array.isArray(value.tags) || !value.tags.every(text)) issues.push('tags doit être une liste de textes')

  const usage = isRecord(value.usage) ? value.usage : {}
  if (!ENVIRONMENTS.includes(usage.environment as Environment)) issues.push('usage.environment inconnu')
  if (!['calme', 'moderee', 'intense'].includes(String(usage.intensity))) issues.push('usage.intensity inconnu')

  const illustration = isRecord(value.illustration) ? value.illustration : {}
  if (!text(illustration.kind)) issues.push('illustration.kind manquant')

  if (!isRecord(value.data)) issues.push('data manquant')

  if (issues.length > 0) {
    throw new ProductDataError(issues.map((issue) => `${String(value.id ?? index)} : ${issue}`))
  }

  return {
    id: value.id as string,
    name: value.name as string,
    brand: value.brand as string,
    category: value.category as string,
    sport: value.sport as string,
    price: value.price as number,
    audienceHint: value.audienceHint as Audience,
    shortDescription: value.shortDescription as string,
    longDescription: value.longDescription as string,
    tags: value.tags as string[],
    usage: {
      environment: usage.environment as Environment,
      intensity: usage.intensity as 'calme' | 'moderee' | 'intense',
      context: text(usage.context) ? usage.context : '',
    },
    illustration: {
      kind: illustration.kind as string,
      hue: typeof illustration.hue === 'number' ? illustration.hue : 20,
    },
    specs: parseSpecs(value.specs, issues),
    data: value.data as Record<string, number | number[]>,
  }
}

interface Catalog {
  products: Product[]
  errors: string[]
}

function loadCatalog(): Catalog {
  const container = raw as unknown
  const list = isRecord(container) && Array.isArray(container.products) ? container.products : []
  const products: Product[] = []
  const errors: string[] = []
  list.forEach((item, index) => {
    try {
      products.push(parseProduct(item, index))
    } catch (error) {
      errors.push(error instanceof Error ? error.message : String(error))
    }
  })
  return { products, errors }
}

const catalog = loadCatalog()

export function listProducts(): Promise<Product[]> {
  return Promise.resolve([...catalog.products])
}

export function getProduct(id: string): Promise<Product | undefined> {
  return Promise.resolve(catalog.products.find((product) => product.id === id))
}

export function catalogErrors(): string[] {
  return [...catalog.errors]
}
