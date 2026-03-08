import { afterEach, describe, expect, it, vi } from 'vitest'
import { clearSession, getAllTrips, getHealth, getItinerary, loginRequest, moveActivity, reorderActivities, saveActivity, saveTrip } from './api'

afterEach(() => {
  clearSession()
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
})

describe('health API client', () => {
  it('uses the default proxy and parses the response', async () => {
    vi.stubEnv('VITE_API_URL', '')
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ status: 'ok', version: '1' }) })
    vi.stubGlobal('fetch', fetchMock)
    await expect(getHealth()).resolves.toEqual({ status: 'ok', version: '1' })
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/health')
  })

  it('uses a configured base URL without duplicate slashes', async () => {
    vi.stubEnv('VITE_API_URL', 'https://api.example.test/api/')
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ status: 'ok', version: '1' }) })
    vi.stubGlobal('fetch', fetchMock)
    await getHealth()
    expect(fetchMock).toHaveBeenCalledWith('https://api.example.test/api/v1/health')
  })

  it('rejects unsuccessful responses', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 503 }))
    await expect(getHealth()).rejects.toThrow('Health check failed with status 503')
  })
})

describe('trip pagination', () => {
  it('returns an empty list for an empty first page', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ items: [], total: 0, limit: 100, offset: 0 }) })
    vi.stubGlobal('fetch', fetchMock)
    await expect(getAllTrips()).resolves.toEqual([])
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('authenticates and reads every page', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ access_token: 'access' }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ items: [{ id: 1 }, { id: 2 }], total: 3, limit: 100, offset: 0 }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ items: [{ id: 3 }], total: 3, limit: 100, offset: 2 }) })
    vi.stubGlobal('fetch', fetchMock)
    await loginRequest('user@example.test', 'password')
    expect(await getAllTrips()).toEqual([{ id: 1 }, { id: 2 }, { id: 3 }])
    expect(fetchMock.mock.calls[1][0]).toBe('/api/v1/trips?limit=100&offset=0')
    expect(fetchMock.mock.calls[2][0]).toBe('/api/v1/trips?limit=100&offset=2')
    expect(fetchMock.mock.calls[1][1].headers.get('Authorization')).toBe('Bearer access')
  })

  it('rejects an incomplete page sequence rather than silently hiding trips', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ items: [], total: 1, limit: 100, offset: 0 }) }))
    await expect(getAllTrips()).rejects.toThrow('pagination did not advance')
  })

  it('deduplicates repeated trips without changing the next page offset', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ items: [{ id: 1 }, { id: 2 }], total: 4 }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ items: [{ id: 2 }, { id: 3 }], total: 4 }) })
    vi.stubGlobal('fetch', fetchMock)
    await expect(getAllTrips()).resolves.toEqual([{ id: 1 }, { id: 2 }, { id: 3 }])
    expect(fetchMock.mock.calls[1][0]).toBe('/api/v1/trips?limit=100&offset=2')
  })

  it('rejects when a later page fails', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce({ ok: true, json: async () => ({ items: [{ id: 1 }], total: 2 }) }).mockResolvedValueOnce({ ok: false, status: 503 }))
    await expect(getAllTrips()).rejects.toThrow('503')
  })

  it('passes the abort signal to later pages and rejects an aborted request', async () => {
    const controller = new AbortController()
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ items: [{ id: 1 }], total: 2 }) })
      .mockImplementationOnce((_url, init: RequestInit) => new Promise((_resolve, reject) => {
        init.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')))
        controller.abort()
      }))
    vi.stubGlobal('fetch', fetchMock)
    await expect(getAllTrips(controller.signal)).rejects.toMatchObject({ name: 'AbortError' })
    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(fetchMock.mock.calls[1][1].signal).toBe(controller.signal)
  })

  it('does not fetch another page under a different account', async () => {
    let finishPage!: (value: unknown) => void
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ access_token: 'first' }) })
      .mockReturnValueOnce(new Promise((resolve) => { finishPage = resolve }))
      .mockResolvedValueOnce({ ok: true, json: async () => ({ access_token: 'second' }) })
    vi.stubGlobal('fetch', fetchMock)
    await loginRequest('first@example.test', 'password')
    const result = getAllTrips()
    await loginRequest('second@example.test', 'password')
    finishPage({ ok: true, json: async () => ({ items: [{ id: 1 }], total: 2 }) })
    await expect(result).rejects.toThrow('Session changed')
    expect(fetchMock).toHaveBeenCalledTimes(3)
  })
})

describe('trip writes', () => {
  it('sends authenticated JSON to the create and update endpoints', async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce({ ok: true, json: async () => ({ access_token: 'access' }) }).mockResolvedValue({ ok: true, json: async () => ({ id: 7 }) })
    vi.stubGlobal('fetch', fetchMock)
    await loginRequest('user@example.test', 'password')
    const data = { title: 'Trip', destination: 'Rome', start_date: '2030-01-01', end_date: '2030-01-02', currency: 'EUR', status: 'draft', cover_url: null }
    await saveTrip(data)
    await saveTrip(data, 7)
    for (const [index, path, method] of [[1, '/api/v1/trips', 'POST'], [2, '/api/v1/trips/7', 'PATCH']] as const) {
      const [url, init] = fetchMock.mock.calls[index]
      expect(url).toBe(path)
      expect(init.method).toBe(method)
      expect(init.headers.get('Authorization')).toBe('Bearer access')
      expect(init.headers.get('Content-Type')).toBe('application/json')
      expect(JSON.parse(init.body)).toEqual(data)
    }
  })
})

describe('itinerary API', () => {
  it('authenticates reorder and cross-day move requests', async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce({ ok: true, json: async () => ({ access_token: 'access' }) }).mockResolvedValue({ ok: true, json: async () => ({}) })
    vi.stubGlobal('fetch', fetchMock)
    await loginRequest('user@example.test', 'password')
    await reorderActivities(7, 10, [21, 20])
    await moveActivity(7, 20, 11, 0)
    for (const [index, path, method, body] of [
      [1, '/api/v1/trips/7/days/10/activities/order', 'PUT', { activity_ids: [21, 20] }],
      [2, '/api/v1/trips/7/activities/20', 'PATCH', { day_id: 11, position: 0 }],
    ] as const) {
      const [url, init] = fetchMock.mock.calls[index]
      expect(url).toBe(path)
      expect(init.method).toBe(method)
      expect(init.headers.get('Authorization')).toBe('Bearer access')
      expect(init.headers.get('Content-Type')).toBe('application/json')
      expect(JSON.parse(init.body)).toEqual(body)
    }
  })
  it('sends authenticated activity creates and updates to owner-scoped routes', async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce({ ok: true, json: async () => ({ access_token: 'access' }) }).mockResolvedValue({ ok: true, json: async () => ({ id: 20 }) })
    vi.stubGlobal('fetch', fetchMock)
    await loginRequest('user@example.test', 'password')
    const data = { title: 'Temple', category: 'sightseeing' as const, start_time: null, end_time: null, notes: null, cost_minor: null }
    await saveActivity(7, 10, data)
    await saveActivity(7, 10, data, 20)
    for (const [index, path, method] of [[1, '/api/v1/trips/7/days/10/activities', 'POST'], [2, '/api/v1/trips/7/activities/20', 'PATCH']] as const) {
      const [url, init] = fetchMock.mock.calls[index]
      expect(url).toBe(path)
      expect(init.method).toBe(method)
      expect(init.headers.get('Authorization')).toBe('Bearer access')
      expect(init.headers.get('Content-Type')).toBe('application/json')
      expect(JSON.parse(init.body)).toEqual(data)
    }
  })
  it('uses the authenticated shared client and forwards cancellation', async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce({ ok: true, json: async () => ({ access_token: 'access' }) }).mockResolvedValueOnce({ ok: true, json: async () => ({ id: 7, days: [] }) })
    vi.stubGlobal('fetch', fetchMock)
    await loginRequest('user@example.test', 'password')
    const controller = new AbortController()
    await expect(getItinerary(7, controller.signal)).resolves.toEqual({ id: 7, days: [] })
    expect(fetchMock.mock.calls[1][0]).toBe('/api/v1/trips/7/itinerary')
    expect(fetchMock.mock.calls[1][1].headers.get('Authorization')).toBe('Bearer access')
    expect(fetchMock.mock.calls[1][1].signal).toBe(controller.signal)
  })
})