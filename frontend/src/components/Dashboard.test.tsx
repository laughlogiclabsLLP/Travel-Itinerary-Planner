import { act, cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Dashboard } from './Dashboard'
import { getAllTrips } from '../lib/api'
import type { Trip } from '../lib/api'

vi.mock('../lib/api', () => ({ getAllTrips: vi.fn() }))
const load = vi.mocked(getAllTrips)
const trip = (values: Partial<Trip>): Trip => ({ id: 1, title: 'Journey', destination: 'Lisbon', start_date: '2999-01-01', end_date: '2999-01-03', currency: 'EUR', status: 'planned', cover_url: null, ...values })
afterEach(() => { cleanup(); vi.resetAllMocks() })

describe('Dashboard', () => {
  it('shows loading skeletons and groups trips with draft taking precedence', async () => {
    let resolve!: (trips: Trip[]) => void
    load.mockReturnValue(new Promise((done) => { resolve = done }))
    render(<Dashboard userId={1} />)
    expect(screen.getByRole('status', { name: 'Loading trips' })).toBeInTheDocument()
    resolve([trip({ title: 'Future' }), trip({ id: 2, title: 'Earlier', start_date: '2000-01-01', end_date: '2000-01-02' }), trip({ id: 3, title: 'Draft journey', status: 'draft', start_date: '2000-01-01', end_date: '2000-01-02' }), trip({ id: 4, title: 'Ongoing', start_date: '2000-01-01' })])
    expect(await screen.findByText('Future')).toBeInTheDocument()
    expect(screen.getByText(/days to go/)).toBeInTheDocument()
    expect(screen.getByText('Trip in progress')).toBeInTheDocument()
    expect(screen.queryByText('Earlier')).not.toBeInTheDocument()
    const user = userEvent.setup()
    await user.click(screen.getByRole('tab', { name: 'Past' }))
    expect(screen.getByText('Earlier')).toBeInTheDocument()
    expect(screen.getByText('Completed')).toBeInTheDocument()
    await user.click(screen.getByRole('tab', { name: 'Draft' }))
    expect(screen.getByText('Draft journey')).toBeInTheDocument()
    expect(screen.getByText('Draft itinerary')).toBeInTheDocument()
  })

  it('offers keyboard accessible tabs and category-specific empty states', async () => {
    load.mockResolvedValue([])
    render(<Dashboard userId={1} />)
    expect(await screen.findByText('No upcoming trips yet')).toBeInTheDocument()
    const user = userEvent.setup()
    const upcoming = screen.getByRole('tab', { name: 'Upcoming' })
    const panel = screen.getByRole('tabpanel', { name: 'Upcoming' })
    expect(panel).toHaveClass('focus-visible:outline', 'focus-visible:outline-ocean')
    upcoming.focus()
    await user.tab()
    expect(panel).toHaveFocus()
    upcoming.focus()
    await user.keyboard('{ArrowRight}')
    expect(screen.getByRole('tab', { name: 'Past' })).toHaveFocus()
    expect(screen.getByRole('tab', { name: 'Past' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByText('No past trips yet')).toBeInTheDocument()
    await user.keyboard('{End}')
    expect(screen.getByText('No draft trips yet')).toBeInTheDocument()
    await user.keyboard('{Home}{ArrowLeft}')
    expect(screen.getByRole('tab', { name: 'Draft' })).toHaveFocus()
  })

  it('uses local calendar dates for today, tomorrow and trips ending today', async () => {
    const now = new Date()
    const localDate = (date: Date) => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
    const tomorrow = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1)
    const yesterday = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1)
    load.mockResolvedValue([
      trip({ title: 'Today', start_date: localDate(now), end_date: localDate(now) }),
      trip({ id: 2, title: 'Tomorrow', start_date: localDate(tomorrow), end_date: localDate(tomorrow) }),
      trip({ id: 3, title: 'Ending today', start_date: localDate(yesterday), end_date: localDate(now) }),
    ])
    render(<Dashboard userId={1} />)
    expect(await screen.findByText('Starts today')).toBeInTheDocument()
    expect(screen.getByText('1 day to go')).toBeInTheDocument()
    expect(screen.getByText('Trip in progress')).toBeInTheDocument()
  })

  it('reports an error and retries the whole request', async () => {
    load.mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce([trip({ title: 'Recovered' })])
    render(<Dashboard userId={1} />)
    expect(await screen.findByRole('alert')).toHaveTextContent('couldn’t load')
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('Recovered')).toBeInTheDocument()
    expect(load).toHaveBeenCalledTimes(2)
  })

  it('aborts stale requests when the user changes', async () => {
    let resolve!: (trips: Trip[]) => void
    load.mockReturnValueOnce(new Promise((done) => { resolve = done })).mockResolvedValueOnce([trip({ title: 'New user trip' })])
    const { rerender } = render(<Dashboard userId={1} />)
    const signal = load.mock.calls[0][0]
    rerender(<Dashboard userId={2} />)
    expect(signal?.aborted).toBe(true)
    expect(await screen.findByText('New user trip')).toBeInTheDocument()
    resolve([trip({ title: 'Old user trip' })])
    await waitFor(() => expect(screen.queryByText('Old user trip')).not.toBeInTheDocument())
  })

  it('ignores a rejected stale request and aborts the active request on unmount', async () => {
    let reject!: (reason: Error) => void
    load.mockReturnValueOnce(new Promise((_, fail) => { reject = fail }))
      .mockReturnValueOnce(new Promise(() => {}))
    const { rerender, unmount } = render(<Dashboard userId={1} />)
    const oldSignal = load.mock.calls[0][0]
    rerender(<Dashboard userId={2} />)
    const activeSignal = load.mock.calls[1][0]
    expect(oldSignal?.aborted).toBe(true)
    await act(async () => { reject(new Error('aborted')) })
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    expect(screen.getByRole('status', { name: 'Loading trips' })).toBeInTheDocument()
    unmount()
    expect(activeSignal?.aborted).toBe(true)
  })
})