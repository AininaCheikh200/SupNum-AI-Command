export function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

/**
 * Exécute une mise à jour dans une View Transition quand le navigateur la
 * supporte, sinon immédiatement. Le CSS gère la transition des variables et
 * `prefers-reduced-motion` annule les durées.
 */
export function withMorph(update: () => void): void {
  const start = (document as Document & { startViewTransition?: (callback: () => void) => unknown }).startViewTransition
  if (typeof start === 'function' && !prefersReducedMotion()) {
    start.call(document, update)
  } else {
    update()
  }
}
