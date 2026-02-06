import { afterEach, describe, expect, it, vi } from 'vitest'
import { clearSession, getAllTrips, getHealth, loginRequest } from './api'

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
})