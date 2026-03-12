import { expect, test } from '@playwright/test'

test('registers, creates a trip, adds activities and persists their order', async ({ page, request }) => {
  expect((await request.post('http://127.0.0.1:8000/api/v1/testing/reset')).status()).toBe(204)

  await page.goto('/register')
  await page.getByLabel('Name', { exact: true }).fill('Journey Tester')
  await page.getByLabel('Email').fill('journey@example.com')
  await page.getByLabel('Password').fill('JourneyPassword123!')
  await page.getByRole('button', { name: 'Create account' }).click()
  await expect(page.getByRole('status')).toBeVisible()
  await page.getByRole('main').getByRole('link', { name: 'Sign in' }).click()
  await page.getByLabel('Email').fill('journey@example.com')
  await page.getByLabel('Password').fill('JourneyPassword123!')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('heading', { name: 'Your account' })).toBeVisible()
  await page.getByRole('link', { name: 'Home', exact: true }).click()

  await page.getByRole('button', { name: 'Create trip' }).click()
  await page.getByLabel('Trip title').fill('Kyoto journey')
  await page.getByLabel('Destination').fill('Kyoto')
  await page.getByLabel('Start date').fill('2030-04-01')
  await page.getByLabel('End date').fill('2030-04-02')
  await page.getByRole('button', { name: 'Save trip' }).click()
  await page.getByRole('tab', { name: /Draft/ }).click()
  await page.getByRole('link', { name: 'View itinerary for Kyoto journey' }).click()

  for (const title of ['Temple', 'Market']) {
    await page.getByRole('button', { name: 'Add activity' }).click()
    await page.getByRole('dialog').getByLabel('Title').fill(title)
    await page.getByRole('button', { name: 'Save activity' }).click()
    await expect(page.getByRole('dialog')).toBeHidden()
    await expect(page.getByRole('heading', { name: title })).toBeVisible()
  }
  await page.getByRole('button', { name: 'Move Market up' }).click()
  await expect(page.getByText('Market moved successfully.')).toBeVisible()
  await page.reload()
  await expect(page.getByRole('tabpanel').locator('li h3')).toHaveText(['Market', 'Temple'])
})