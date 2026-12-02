import type { Product } from '../types'

export function comfortOf(product: Product): number {
  const value = product.data.comfort
  return typeof value === 'number' ? Math.max(0, Math.min(100, Math.round(value))) : 0
}

export function comfortLabel(value: number): string {
  if (value >= 75) return 'Très confortable'
  if (value >= 55) return 'Confortable'
  if (value >= 35) return 'Confort moyen'
  return 'Confort minimal'
}
