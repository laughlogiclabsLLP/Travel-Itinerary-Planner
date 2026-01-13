import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { apiRequest, clearSession, loginRequest, logoutRequest, onSessionExpired, refreshSession } from './api'

const response = (status: number, data: unknown = {}) => ({ ok: status >= 200 && status < 300, status, json: async () => data })

beforeEach(() => clearSession())
afterEach(() => { clearSession(); vi.unstubAllGlobals() })

describe('session race and error handling', () => {
  it('ignores a refresh that finishes after a newer login', async () => {
    let release!: (value: ReturnType<typeof response>) => void
    const pending = new Promise<ReturnType<typeof response>>((resolve) => { release = resolve })
    const fetchMock = vi.fn((url: string, init?: RequestInit) => {
      if (url.endsWith('/refresh')) return pending
      if (url.endsWith('/login')) return Promise.resolve(response(200, { access_token: 'new-login' }))
      return Promise.resolve(response(200, { authorization: new Headers(init?.headers).get('Authorization') }))
    })
    vi.stubGlobal('fetch', fetchMock)
    const refresh = refreshSession()
    await loginRequest('alex@example.com', 'password')
    release(response(200, { access_token: 'stale-refresh' }))
    await expect(refresh).resolves.toBeNull()
    await expect(apiRequest('/me')).resolves.toEqual({ authorization: 'Bearer new-login' })
  })

  it('retries a late 401 with the already refreshed token without another rotation', async () => {
    let release!: (value: ReturnType<typeof response>) => void
    const lateResponse = new Promise<ReturnType<typeof response>>((resolve) => { release = resolve })
    const fetchMock = vi.fn((url: string, init?: RequestInit) => {
      const authorization = new Headers(init?.headers).get('Authorization')
      if (url.endsWith('/login')) return Promise.resolve(response(200, { access_token: 'old' }))
      if (url.endsWith('/refresh')) return Promise.resolve(response(200, { access_token: 'new' }))
      if (url.endsWith('/late') && authorization === 'Bearer old') return lateResponse
      return Promise.resolve(authorization === 'Bearer old' ? response(401) : response(200, { authorization }))
    })
    vi.stubGlobal('fetch', fetchMock)
    await loginRequest('alex@example.com', 'password')
    const late = apiRequest('/late')
    await expect(apiRequest('/first')).resolves.toEqual({ authorization: 'Bearer new' })
    release(response(401))
    await expect(late).resolves.toEqual({ authorization: 'Bearer new' })
    expect(fetchMock.mock.calls.filter(([url]) => url.endsWith('/refresh'))).toHaveLength(1)
  })

  it('notifies listeners when refresh fails due to a network error', async () => {
    const expired = vi.fn()
    const unsubscribe = onSessionExpired(expired)
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('offline')))
    try {
      await expect(refreshSession()).resolves.toBeNull()
      expect(expired).toHaveBeenCalledTimes(1)
    } finally { unsubscribe() }
  })

  it('clears the token even when logout fails', async () => {
    const fetchMock = vi.fn((url: string, init?: RequestInit) => {
      if (url.endsWith('/login')) return Promise.resolve(response(200, { access_token: 'old' }))
      if (url.endsWith('/logout')) return Promise.resolve(response(503))
      return Promise.resolve(response(200, { authorization: new Headers(init?.headers).get('Authorization') }))
    })
    vi.stubGlobal('fetch', fetchMock)
    await loginRequest('alex@example.com', 'password')
    await expect(logoutRequest()).rejects.toMatchObject({ status: 503 })
    await expect(apiRequest('/me')).resolves.toEqual({ authorization: null })
  })
})