import { act, cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Dashboard } from './Dashboard'
import { getAllTrips } from '../lib/api'
import type { Trip } from '../lib/api'

vi.mock('../lib/api', () => ({ getAllTrips: vi.fn() }))

const load = vi.mocked(getAllTrips)
const trip = (id: number, title: string, start_date: string, end_date: string, status = 'planned'): Trip => ({
  id, title, start_date, end_date, status, destination: 'Lisbon', currency: 'EUR', cover_url: null,
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.restoreAllMocks()
  vi.resetAllMocks()
})

describe('Dashboard navigation and calendar boundaries', () => {
  it('updates countdowns and categories at local midnight without refetching', async () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date(2026, 0, 1, 23, 59, 59))
    load.mockResolvedValue([
      trip(1, 'Ending today', '2026-01-01', '2026-01-01'),
      trip(2, 'Starting tomorrow', '2026-01-02', '2026-01-02'),
      trip(3, 'Later trip', '2026-01-03', '2026-01-03'),
    ])
    const { unmount } = render(<Dashboard userId={1} />)
    await act(async () => {})
    expect(screen.getByText('1 day to go')).toBeInTheDocument()
    expect(screen.getByText('2 days to go')).toBeInTheDocument()
    await act(async () => { vi.advanceTimersByTime(1000) })
    expect(screen.queryByText('Ending today')).not.toBeInTheDocument()
    expect(screen.getByText('Starts today')).toBeInTheDocument()
    expect(screen.getByText('1 day to go')).toBeInTheDocument()
    await act(async () => { screen.getByRole('tab', { name: 'Past' }).click() })
    expect(screen.getByText('Ending today')).toBeInTheDocument()
    expect(load).toHaveBeenCalledTimes(1)
    unmount()
    expect(vi.getTimerCount()).toBe(0)
  })

  it('refreshes and reschedules after a suspended page regains focus', async () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date(2026, 0, 1, 12))
    load.mockResolvedValue([trip(1, 'Trip', '2026-01-03', '2026-01-03')])
    render(<Dashboard userId={1} />)
    await act(async () => {})
    expect(screen.getByText('2 days to go')).toBeInTheDocument()
    vi.setSystemTime(new Date(2026, 0, 2, 23, 59, 59))
    await act(async () => { window.dispatchEvent(new Event('focus')) })
    expect(screen.getByText('1 day to go')).toBeInTheDocument()
    await act(async () => { vi.advanceTimersByTime(1000) })
    expect(screen.getByText('Starts today')).toBeInTheDocument()
    expect(load).toHaveBeenCalledTimes(1)
  })

  it('uses roving tab stops and associates each selected tab with its visible panel', async () => {
    load.mockResolvedValue([])
    const user = userEvent.setup()
    render(<Dashboard userId={1} />)
    await screen.findByText('No upcoming trips yet')
    const upcoming = screen.getByRole('tab', { name: 'Upcoming' })
    const past = screen.getByRole('tab', { name: 'Past' })
    const draft = screen.getByRole('tab', { name: 'Draft' })
    await user.tab()
    expect(screen.getByRole('button', { name: 'Create trip' })).toHaveFocus()
    await user.tab()
    expect(upcoming).toHaveFocus()
    expect(past).toHaveAttribute('tabindex', '-1')
    expect(draft).toHaveAttribute('tabindex', '-1')

    await user.keyboard('{ArrowLeft}')
    expect(draft).toHaveFocus()
    expect(draft).toHaveAttribute('aria-selected', 'true')
    expect(upcoming).toHaveAttribute('aria-selected', 'false')
    expect(upcoming).toHaveAttribute('tabindex', '-1')
    const panel = screen.getByRole('tabpanel', { name: 'Draft' })
    expect(draft).toHaveAttribute('aria-controls', panel.id)
    expect(panel).toHaveAttribute('aria-labelledby', draft.id)
    expect(screen.getAllByRole('tabpanel')).toHaveLength(1)
    await user.tab()
    expect(panel).toHaveFocus()

    draft.focus()
    await user.keyboard('{ArrowRight}')
    expect(upcoming).toHaveFocus()
    await user.keyboard('{End}{ArrowLeft}')
    expect(past).toHaveFocus()
    expect(screen.getByRole('tabpanel', { name: 'Past' })).toBeVisible()
  })

  it('classifies inclusive dates using the local calendar day even when UTC is tomorrow', async () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-01-01T00:30:00Z'))
    // Simulate a local clock still on December 31 independently of the host time zone.
    vi.spyOn(Date.prototype, 'getFullYear').mockReturnValue(2025)
    vi.spyOn(Date.prototype, 'getMonth').mockReturnValue(11)
    vi.spyOn(Date.prototype, 'getDate').mockReturnValue(31)
    load.mockResolvedValue([
      trip(1, 'Last day', '2025-12-30', '2025-12-31'),
      trip(2, 'Today only', '2025-12-31', '2025-12-31'),
      trip(3, 'New year', '2026-01-01', '2026-01-02'),
      trip(4, 'Later', '2026-01-02', '2026-01-02'),
      trip(5, 'Ended yesterday', '2025-12-29', '2025-12-30'),
      trip(6, 'Old draft', '2025-12-29', '2025-12-30', 'draft'),
    ])
    await act(async () => { render(<Dashboard userId={1} />) })
    const card = (title: string) => within(screen.getByRole('heading', { name: title }).closest('article')!)
    expect(card('Last day').getByText('Trip in progress')).toBeInTheDocument()
    expect(card('Today only').getByText('Starts today')).toBeInTheDocument()
    expect(card('New year').getByText('1 day to go')).toBeInTheDocument()
    expect(card('Later').getByText('2 days to go')).toBeInTheDocument()
    expect(screen.queryByText('Ended yesterday')).not.toBeInTheDocument()
    await act(async () => { screen.getByRole('tab', { name: 'Past' }).click() })
    expect(card('Ended yesterday').getByText('Completed')).toBeInTheDocument()
    expect(screen.queryByText('Last day')).not.toBeInTheDocument()
    await act(async () => { screen.getByRole('tab', { name: 'Draft' }).click() })
    expect(card('Old draft').getByText('Draft itinerary')).toBeInTheDocument()
  })
})