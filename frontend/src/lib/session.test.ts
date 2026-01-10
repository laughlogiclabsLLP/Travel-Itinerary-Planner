import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { apiRequest, clearSession, loginRequest, logoutRequest, onSessionExpired } from './api'

const response = (status: number, data: unknown = {}) => ({ ok: status >= 200 && status < 300, status, json: async () => data })

beforeEach(() => clearSession())
afterEach(() => { clearSession(); vi.unstubAllGlobals() })

describe('authenticated API requests', () => {
  it('does not refresh an invalid login', async () => {
    const fetchMock = vi.fn().mockResolvedValue(response(401))
    vi.stubGlobal('fetch', fetchMock)
    await expect(loginRequest('wrong@example.com', 'wrong')).rejects.toMatchObject({ status: 401 })
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(fetchMock.mock.calls[0][0]).toBe('/api/v1/auth/login')
  })

  it('shares one rotation across concurrent 401s and retries with the new token', async () => {
    let release!: (value: ReturnType<typeof response>) => void
    const pending = new Promise<ReturnType<typeof response>>((resolve) => { release = resolve })
    const fetchMock = vi.fn((url: string, init?: RequestInit) => {
      if (url.endsWith('/login')) return Promise.resolve(response(200, { access_token: 'old' }))
      if (url.endsWith('/refresh')) return pending
      return Promise.resolve(new Headers(init?.headers).get('Authorization') === 'Bearer old' ? response(401) : response(200, { ok: true }))
    })
    vi.stubGlobal('fetch', fetchMock)
    await loginRequest('a@example.com', 'password')
    const first = apiRequest('/me')
    const second = apiRequest('/other')
    await vi.waitFor(() => expect(fetchMock.mock.calls.filter(([url]) => url.endsWith('/refresh'))).toHaveLength(1))
    release(response(200, { access_token: 'new' }))
    await expect(Promise.all([first, second])).resolves.toEqual([{ ok: true }, { ok: true }])
    expect(fetchMock.mock.calls.filter(([url]) => url.endsWith('/refresh'))).toHaveLength(1)
    const retries = fetchMock.mock.calls.filter(([url, init]) => !url.includes('/auth/') && new Headers(init?.headers).get('Authorization') === 'Bearer new')
    expect(retries).toHaveLength(2)
    expect(retries[0][1]?.credentials).toBe('include')
  })

  it('expires the session when rotation fails without retrying indefinitely', async () => {
    const expired = vi.fn()
    const unsubscribe = onSessionExpired(expired)
    const fetchMock = vi.fn((url: string) => Promise.resolve(url.endsWith('/login') ? response(200, { access_token: 'old' }) : response(401)))
    vi.stubGlobal('fetch', fetchMock)
    await loginRequest('a@example.com', 'password')
    await expect(apiRequest('/me')).rejects.toMatchObject({ status: 401 })
    expect(fetchMock).toHaveBeenCalledTimes(3)
    expect(expired).toHaveBeenCalledTimes(1)
    unsubscribe()
  })

  it('clears the session if the retried request is still unauthorized', async () => {
    const expired = vi.fn()
    const unsubscribe = onSessionExpired(expired)
    const fetchMock = vi.fn((url: string) => Promise.resolve(
      url.endsWith('/login') ? response(200, { access_token: 'old' }) :
        url.endsWith('/refresh') ? response(200, { access_token: 'new' }) : response(401),
    ))
    vi.stubGlobal('fetch', fetchMock)
    await loginRequest('a@example.com', 'password')
    await expect(apiRequest('/me')).rejects.toMatchObject({ status: 401 })
    expect(fetchMock).toHaveBeenCalledTimes(4)
    expect(expired).toHaveBeenCalledTimes(1)
    unsubscribe()
  })

  it('does not allow a pending refresh to reinstate a logged-out token', async () => {
    let release!: (value: ReturnType<typeof response>) => void
    const pending = new Promise<ReturnType<typeof response>>((resolve) => { release = resolve })
    const fetchMock = vi.fn((url: string) => {
      if (url.endsWith('/login')) return Promise.resolve(response(200, { access_token: 'old' }))
      if (url.endsWith('/refresh')) return pending
      if (url.endsWith('/logout')) return Promise.resolve(response(204))
      return Promise.resolve(response(401))
    })
    vi.stubGlobal('fetch', fetchMock)
    await loginRequest('a@example.com', 'password')
    const request = apiRequest('/me')
    await vi.waitFor(() => expect(fetchMock.mock.calls.some(([url]) => url.endsWith('/refresh'))).toBe(true))
    await logoutRequest()
    release(response(200, { access_token: 'new' }))
    await expect(request).rejects.toMatchObject({ status: 401 })
    expect(fetchMock.mock.calls.filter(([url]) => url.endsWith('/me'))).toHaveLength(1)
  })
})