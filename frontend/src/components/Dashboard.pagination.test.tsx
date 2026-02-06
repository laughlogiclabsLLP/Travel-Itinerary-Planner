import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { Dashboard } from './Dashboard'
import { clearSession } from '../lib/api'
import type { Trip } from '../lib/api'

afterEach(() => {
  cleanup()
  clearSession()
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

it('discards partial pages on failure and restarts pagination from the beginning on retry', async () => {
  const trip = (id: number, title: string): Trip => ({
    id, title, destination: 'Lisbon', start_date: '2999-01-01', end_date: '2999-01-02',
    currency: 'EUR', status: 'planned', cover_url: null,
  })
  const page = (items: Trip[], offset: number) => ({
    ok: true, status: 200, json: async () => ({ items, offset, total: 2, limit: 100 }),
  })
  const fetchMock = vi.fn()
    .mockResolvedValueOnce(page([trip(1, 'Outdated partial trip')], 0))
    .mockResolvedValueOnce({ ok: false, status: 503 })
    .mockResolvedValueOnce(page([trip(1, 'Refreshed first trip')], 0))
    .mockResolvedValueOnce(page([trip(2, 'Second trip')], 1))
  vi.stubEnv('VITE_API_URL', '')
  vi.stubGlobal('fetch', fetchMock)
  render(<Dashboard userId={1} />)

  expect(await screen.findByRole('alert')).toHaveTextContent('couldn’t load your trips')
  expect(screen.queryByText('Outdated partial trip')).not.toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
  expect(await screen.findByText('Refreshed first trip')).toBeInTheDocument()
  expect(screen.getByText('Second trip')).toBeInTheDocument()
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  expect(screen.queryByText('Outdated partial trip')).not.toBeInTheDocument()
  expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
    '/api/v1/trips?limit=100&offset=0', '/api/v1/trips?limit=100&offset=1',
    '/api/v1/trips?limit=100&offset=0', '/api/v1/trips?limit=100&offset=1',
  ])
  const signals = fetchMock.mock.calls.map(([, init]) => init.signal as AbortSignal)
  expect(signals[0]).toBe(signals[1])
  expect(signals[0].aborted).toBe(true)
  expect(signals[2]).toBe(signals[3])
  expect(signals[2]).not.toBe(signals[0])
  expect(signals[2].aborted).toBe(false)
})