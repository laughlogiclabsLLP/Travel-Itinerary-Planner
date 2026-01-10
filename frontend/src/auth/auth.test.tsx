import { StrictMode } from 'react'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter, useLocation } from 'react-router-dom'
import App from '../App.tsx'
import { clearSession } from '../lib/api'
import { FeaturesProvider, useFeatures } from '../features/FeaturesContext'
import { safeReturnTo } from '../components/ProtectedRoute'

const result = (status: number, data: unknown = {}) => ({ ok: status >= 200 && status < 300, status, json: async () => data })
const user = { id: 1, email: 'alex@example.com', display_name: 'Alex', role: 'user' }
beforeEach(() => clearSession())
afterEach(() => { cleanup(); clearSession(); vi.unstubAllGlobals() })

function mockApi(options: { restore?: boolean; invalid?: boolean } = {}) {
  const fetchMock = vi.fn((url: string) => {
    if (url.endsWith('/auth/refresh')) return Promise.resolve(options.restore ? result(200, { access_token: 'restored' }) : result(401))
    if (url.endsWith('/auth/login')) return Promise.resolve(options.invalid ? result(401) : result(200, { access_token: 'logged-in' }))
    if (url.endsWith('/auth/register')) return Promise.resolve(result(201, { message: 'If registration is available, your request has been accepted.' }))
    if (url.endsWith('/auth/logout')) return Promise.resolve(result(204))
    if (url.endsWith('/me')) return Promise.resolve(result(200, user))
    if (url.endsWith('/config/features')) return Promise.resolve(result(200, { maps: { enabled: false, reason: 'Missing key' } }))
    return Promise.resolve(result(200, { status: 'ok', version: '1' }))
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}
const mount = (path: string) => render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>)

describe('authentication screens', () => {
  it('validates login fields and displays invalid credentials without refreshing login', async () => {
    const fetchMock = mockApi({ invalid: true })
    const actor = userEvent.setup()
    mount('/login')
    const button = await screen.findByRole('button', { name: 'Sign in' })
    await waitFor(() => expect(button).toBeEnabled())
    await actor.click(button)
    expect(await screen.findByText('Enter a valid email address')).toBeInTheDocument()
    expect(screen.getByText('Enter your password')).toBeInTheDocument()
    await actor.type(screen.getByLabelText('Email'), 'alex@example.com')
    await actor.type(screen.getByLabelText('Password'), 'incorrect')
    await actor.click(button)
    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password')
    expect(fetchMock.mock.calls.filter(([url]) => url.endsWith('/auth/refresh'))).toHaveLength(1)
    expect(fetchMock.mock.calls.filter(([url]) => url.endsWith('/auth/login'))).toHaveLength(1)
  })

  it('validates registration and displays the generic server response', async () => {
    const fetchMock = mockApi()
    const actor = userEvent.setup()
    mount('/register')
    await actor.click(screen.getByRole('button', { name: 'Create account' }))
    expect(await screen.findByText('Enter your name')).toBeInTheDocument()
    expect(screen.getByText('Enter a valid email address')).toBeInTheDocument()
    expect(screen.getByText('Use at least 12 characters')).toBeInTheDocument()
    await actor.type(screen.getByLabelText('Name'), 'Alex')
    await actor.type(screen.getByLabelText('Email'), 'alex@example.com')
    await actor.type(screen.getByLabelText('Password'), 'long-password-123')
    await actor.click(screen.getByRole('button', { name: 'Create account' }))
    expect(await screen.findByRole('status')).toHaveTextContent('If registration is available')
    expect(fetchMock.mock.calls.filter(([url]) => url.endsWith('/auth/register'))).toHaveLength(1)
  })

  it('restores a session from the cookie on reload and logs out', async () => {
    const fetchMock = mockApi({ restore: true })
    const actor = userEvent.setup()
    mount('/account')
    expect(await screen.findByRole('heading', { name: 'Your account' })).toBeInTheDocument()
    expect(screen.getByText('alex@example.com')).toBeInTheDocument()
    await actor.click(screen.getByRole('button', { name: 'Logout' }))
    expect(await screen.findByRole('heading', { name: 'Sign in' })).toBeInTheDocument()
    expect(fetchMock.mock.calls.filter(([url]) => url.endsWith('/auth/logout'))).toHaveLength(1)
    expect(localStorage.length).toBe(0)
  })

  it('returns to the protected destination after successful login', async () => {
    mockApi()
    const actor = userEvent.setup()
    function Location() { const location = useLocation(); return <output data-testid="location">{location.pathname}{location.search}{location.hash}</output> }
    render(<MemoryRouter initialEntries={['/account?tab=profile#details']}><App /><Location /></MemoryRouter>)
    expect(await screen.findByRole('heading', { name: 'Sign in' })).toBeInTheDocument()
    await actor.type(screen.getByLabelText('Email'), 'alex@example.com')
    await actor.type(screen.getByLabelText('Password'), 'password')
    await actor.click(screen.getByRole('button', { name: 'Sign in' }))
    expect(await screen.findByRole('heading', { name: 'Your account' })).toBeInTheDocument()
    expect(screen.getByText('alex@example.com')).toBeInTheDocument()
    expect(screen.getByTestId('location')).toHaveTextContent('/account?tab=profile#details')
  })

  it('rejects unsafe return URLs', () => {
    for (const url of ['https://evil.example', '//evil.example', '/\\evil.example', '/\nevil']) expect(safeReturnTo(url)).toBe('/account')
    expect(safeReturnTo('/account?tab=profile#details')).toBe('/account?tab=profile#details')
  })
})

describe('feature flags', () => {
  it('fetches once in Strict Mode and exposes flags to multiple consumers', async () => {
    const fetchMock = mockApi()
    function Consumer() {
      const { features, loading, error } = useFeatures()
      return <p>{loading ? 'Loading' : error ? 'Error' : String(features.maps.enabled)}</p>
    }
    render(<StrictMode><FeaturesProvider><Consumer /><Consumer /></FeaturesProvider></StrictMode>)
    expect(await screen.findAllByText('false')).toHaveLength(2)
    expect(fetchMock.mock.calls.filter(([url]) => url.endsWith('/config/features'))).toHaveLength(1)
  })
  it('exposes an error when flags cannot be loaded', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('offline')))
    function Consumer() { const { error } = useFeatures(); return <p>{error ? 'Unavailable' : 'Loading'}</p> }
    render(<FeaturesProvider><Consumer /></FeaturesProvider>)
    expect(await screen.findByText('Unavailable')).toBeInTheDocument()
  })
})