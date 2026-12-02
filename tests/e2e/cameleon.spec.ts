import { expect, test, type Page } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import { mkdir } from 'node:fs/promises'

const PRODUCTS = [
  { id: 'chaussettes-run-500', layout: 'cocon' },
  { id: 'velo-gravel-van-rysel', layout: 'cockpit' },
  { id: 'ballon-kipsta-first-kick', layout: 'cocon' },
  { id: 'tente-quechua-mh100', layout: 'atelier' },
  { id: 'kayak-itiwit-100', layout: 'atelier' },
]

async function collectProblems(page: Page): Promise<string[]> {
  const problems: string[] = []
  page.on('console', (message) => {
    if (message.type() === 'error' || message.type() === 'warning') problems.push(`${message.type()}: ${message.text()}`)
  })
  page.on('pageerror', (error) => problems.push(`pageerror: ${error.message}`))
  return problems
}

async function axeCheck(page: Page, label: string) {
  const results = await new AxeBuilder({ page }).analyze()
  const blocking = results.violations.filter((violation) => violation.impact === 'serious' || violation.impact === 'critical')
  expect(blocking, `${label}: ${blocking.map((violation) => violation.id).join(', ')}`).toEqual([])
}

test('accueil : cinq cartes et navigation clavier', async ({ page }) => {
  const problems = await collectProblems(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('mur caméléon')
  await expect(page.locator('.card')).toHaveCount(5)

  await page.keyboard.press('Tab')
  await expect(page.locator('.skip-link')).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page.locator('#contenu')).toBeVisible()

  await page.locator('.card').first().click()
  await expect(page).toHaveURL(/\/produit\/chaussettes-run-500/)
  expect(problems, problems.join('\n')).toEqual([])
})

test('changement de produit et de niveau : la page se métamorphose', async ({ page }) => {
  const problems = await collectProblems(page)
  await page.goto('/produit/chaussettes-run-500')
  const before = await page.locator('.headline').innerText()
  await expect(page.locator('.product')).toHaveAttribute('data-layout', 'cocon')

  await page.locator('#product-switcher').selectOption('velo-gravel-van-rysel')
  await expect(page).toHaveURL(/velo-gravel-van-rysel/)
  await expect(page.locator('.headline')).not.toHaveText(before)
  await expect(page.locator('.product')).toHaveAttribute('data-layout', 'cockpit')
  await expect(page.locator('.product')).toHaveAttribute('data-level', 'sportif')

  await page.getByRole('button', { name: 'Débutant' }).click()
  await expect(page.locator('.product')).toHaveAttribute('data-layout', 'cocon')
  await page.getByRole('button', { name: 'Expert' }).click()
  await expect(page.locator('.product')).toHaveAttribute('data-layout', 'cockpit')
  await expect(page.locator('.inspector')).toHaveCount(0)
  await page.getByRole('button', { name: /Pourquoi cette page/ }).click()
  await expect(page.getByRole('complementary', { name: 'Inspecteur de persona' })).toBeVisible()
  expect(problems, problems.join('\n')).toEqual([])
})

test('calculateurs : chaussettes et vélo', async ({ page }) => {
  const problems = await collectProblems(page)
  await page.goto('/produit/chaussettes-run-500')
  const size = page.getByRole('region', { name: 'Trouver sa taille' })
  await size.getByLabel('Longueur de pied').fill('25')
  await expect(size.locator('.result')).toContainText('Pointure 40')

  await page.goto('/produit/velo-gravel-van-rysel')
  const pressure = page.getByRole('region', { name: 'Pression des pneus' })
  await pressure.getByLabel('Poids cycliste').fill('75')
  await pressure.getByLabel('Poids vélo').fill('10')
  await pressure.getByLabel('Largeur pneu').fill('40')
  await pressure.getByLabel('Terrain').selectOption('gravel')
  await expect(pressure.locator('.result')).toContainText('Avant')
  await expect(pressure.locator('.result')).toContainText('Arrière')
  expect(problems, problems.join('\n')).toEqual([])
})

test('accessibilité axe sur toutes les pages', async ({ page }) => {
  await page.goto('/')
  await axeCheck(page, 'accueil')
  await page.goto('/a-propos')
  await axeCheck(page, 'à propos')
  for (const product of PRODUCTS) {
    await page.goto(`/produit/${product.id}`)
    await axeCheck(page, product.id)
  }
})

test('screenshots 360 / 768 / 1440 pour chaque produit', async ({ page }) => {
  await mkdir('reports/screenshots', { recursive: true })
  for (const viewport of [
    { width: 360, height: 800 },
    { width: 768, height: 1000 },
    { width: 1440, height: 1100 },
  ]) {
    await page.setViewportSize(viewport)
    for (const product of PRODUCTS) {
      await page.goto(`/produit/${product.id}`)
      await page.waitForTimeout(900)
      await expect(page.locator('.product')).toHaveAttribute('data-layout', product.layout)
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1)
      expect(overflow, `${product.id} @ ${viewport.width}px : débordement horizontal`).toBe(false)
      await page.screenshot({ path: `reports/screenshots/${product.id}-${viewport.width}.png`, fullPage: true })
    }
  }
})

test('mouvement réduit : la bascule reste instantanée et stable', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/produit/velo-gravel-van-rysel')
  await page.getByRole('button', { name: 'Débutant' }).click()
  await expect(page.locator('.product')).toHaveAttribute('data-layout', 'cocon')
  await page.getByRole('button', { name: 'Expert' }).click()
  await expect(page.locator('.product')).toHaveAttribute('data-layout', 'cockpit')
})
