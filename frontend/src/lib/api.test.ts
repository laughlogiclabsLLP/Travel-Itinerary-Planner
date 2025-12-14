import { afterEach, describe, expect, it, vi } from 'vitest'
import { getHealth } from './api'

afterEach(() => {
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